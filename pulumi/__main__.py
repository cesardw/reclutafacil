import json
import pulumi
import pulumi_aws as aws

config = pulumi.Config()
# Opcional: restringe SSH a tu IP pública (ej. "203.0.113.10/32"). Por defecto queda abierto si no se define.
ssh_cidr = config.get("ssh_cidr") or "0.0.0.0/0"
# Nombre de tu Key Pair existente en AWS EC2 (si usarás SSH)
key_name = config.get("key_name")

# 1. Buscar la AMI oficial más reciente de Ubuntu 24.04 LTS (x86_64)
ubuntu_ami = aws.ec2.get_ami(
    most_recent=True,
    owners=["099720109477"],  # Canonical
    filters=[
        {"name": "name", "values": ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]},
        {"name": "virtualization-type", "values": ["hvm"]},
    ],
)

# 2. VPC por defecto y sus subredes pto. 22
default_vpc = aws.ec2.get_vpc(default=True)

# 3. Security Group: solo puertos necesarios (Prometheus 9090 y Grafana 3000 quedan privados)
web_sg = aws.ec2.SecurityGroup(
    "portal-empleo-sg",
    description="Security group para portal-empleo (SSH, HTTP, HTTPS y puerto app)",
    vpc_id=default_vpc.id,
    ingress=[
        aws.ec2.SecurityGroupIngressArgs(
            description="SSH",
            protocol="tcp",
            from_port=22,
            to_port=22,
            cidr_blocks=[ssh_cidr],
        ),
        aws.ec2.SecurityGroupIngressArgs(
            description="HTTP",
            protocol="tcp",
            from_port=80,
            to_port=80,
            cidr_blocks=["0.0.0.0/0"],
        ),
        aws.ec2.SecurityGroupIngressArgs(
            description="HTTPS",
            protocol="tcp",
            from_port=443,
            to_port=443,
            cidr_blocks=["0.0.0.0/0"],
        ),
        aws.ec2.SecurityGroupIngressArgs(
            description="Flask/Gunicorn directo (opcional mientras configuras Nginx)",
            protocol="tcp",
            from_port=5000,
            to_port=5000,
            cidr_blocks=["0.0.0.0/0"],
        ),
    ],
    egress=[
        aws.ec2.SecurityGroupEgressArgs(
            protocol="-1",
            from_port=0,
            to_port=0,
            cidr_blocks=["0.0.0.0/0"],
        )
    ],
    tags={"Name": "portal-empleo-sg", "Project": "portal-empleo"},
)

# 4. Repositorio Amazon ECR para la imagen Docker de la app
ecr_repo = aws.ecr.Repository(
    "reclutafacil-repo",
    name="reclutafacil",
    image_tag_mutability="MUTABLE",
    image_scanning_configuration=aws.ecr.RepositoryImageScanningConfigurationArgs(
        scan_on_push=True,
    ),
    tags={"Project": "portal-empleo"},
)

# Política de ciclo de vida para no acumular imágenes viejas en ECR (conserva las últimas 5)
aws.ecr.LifecyclePolicy(
    "reclutafacil-lifecycle",
    repository=ecr_repo.name,
    policy=json.dumps({
        "rules": [
            {
                "rulePriority": 1,
                "description": "Mantener solo las ultimas 5 imagenes",
                "selection": {
                    "tagStatus": "any",
                    "countType": "imageCountMoreThan",
                    "countNumber": 5,
                },
                "action": {"type": "expire"},
            }
        ]
    }),
)

# 5. Rol IAM para EC2 (permite hacer pull de ECR y usar AWS SSM Session Manager)
ec2_role = aws.iam.Role(
    "portal-empleo-ec2-role",
    assume_role_policy=json.dumps({
        "Version": "2012-10-17",
        "Statement": [{
            "Effect": "Allow",
            "Principal": {"Service": "ec2.amazonaws.com"},
            "Action": "sts:AssumeRole",
        }],
    }),
)

aws.iam.RolePolicyAttachment(
    "ecr-readonly-attachment",
    role=ec2_role.name,
    policy_arn="arn:aws:iam::aws:policy/AmazonEC2ContainerRegistryReadOnly",
)

aws.iam.RolePolicyAttachment(
    "ssm-core-attachment",
    role=ec2_role.name,
    policy_arn="arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore",
)

instance_profile = aws.iam.InstanceProfile(
    "portal-empleo-instance-profile",
    role=ec2_role.name,
)

# 6. Script user_data para instalar Docker, Docker Compose y preparar /opt/portal-empleo
user_data_script = """#!/bin/bash
set -e

apt-get update -y
apt-get install -y ca-certificates curl gnupg unzip

# Instalar Docker Engine y Docker Compose plugin
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
chmod a+r /etc/apt/keyrings/docker.gpg

echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null

apt-get update -y
apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

systemctl enable docker
systemctl start docker
usermod -aG docker ubuntu

# Instalar AWS CLI v2 (para login en ECR desde el servidor)
curl -s "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "/tmp/awscliv2.zip"
unzip -q /tmp/awscliv2.zip -d /tmp
/tmp/aws/install
rm -rf /tmp/aws /tmp/awscliv2.zip

# Preparar directorio del proyecto
mkdir -p /opt/portal-empleo/monitoring/grafana/provisioning
mkdir -p /opt/portal-empleo/monitoring/grafana/dashboards
chown -R ubuntu:ubuntu /opt/portal-empleo
"""

# 7. Instancia EC2 t3.small (2 vCPU, 2 GB RAM) con volumen gp3 de 25 GB
server = aws.ec2.Instance(
    "portal-empleo-ec2",
    instance_type="t3.small",
    ami=ubuntu_ami.id,
    vpc_security_group_ids=[web_sg.id],
    iam_instance_profile=instance_profile.name,
    key_name=key_name,
    user_data=user_data_script,
    root_block_device=aws.ec2.InstanceRootBlockDeviceArgs(
        volume_size=25,
        volume_type="gp3",
        delete_on_termination=True,
    ),
    tags={"Name": "portal-empleo-server", "Project": "portal-empleo"},
)

# 8. Elastic IP para que la IP pública no cambie si reinicias la instancia
eip = aws.ec2.Eip(
    "portal-empleo-eip",
    instance=server.id,
    domain="vpc",
    tags={"Name": "portal-empleo-eip", "Project": "portal-empleo"},
)

# Outputs clave para configurar luego GitHub Actions
pulumi.export("ec2_instance_id", server.id)
pulumi.export("ec2_public_ip", eip.public_ip)
pulumi.export("ecr_repository_url", ecr_repo.repository_url)