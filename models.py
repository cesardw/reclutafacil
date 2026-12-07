from datetime import datetime
from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import UniqueConstraint
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class Usuario(UserMixin, db.Model):
    __tablename__ = "usuarios"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    rol = db.Column(db.String(20), default="user", nullable=False)

    vacantes = db.relationship(
        "Vacante", backref="propietario", lazy=True,
        cascade="all, delete-orphan"
    )

    def establecer_password(self, password):
        self.password_hash = generate_password_hash(password, method='pbkdf2:sha256', salt_length=16)

    def verificar_password(self, password):
        return check_password_hash(self.password_hash, password)

    def es_admin(self):
        return self.rol == "admin"


class Vacante(db.Model):
    __tablename__ = "vacantes"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)
    puesto = db.Column(db.String(150), nullable=False)
    empresa = db.Column(db.String(150), nullable=False)
    descripcion = db.Column(db.Text, nullable=False)
    ubicacion = db.Column(db.String(150), nullable=False)
    salario = db.Column(db.String(100))
    fecha_publicacion = db.Column(db.DateTime, default=datetime.utcnow)
    estado = db.Column(db.String(30), default="Disponible", nullable=False)

    postulaciones = db.relationship(
        "Postulacion", backref="vacante", lazy=True,
        cascade="all, delete-orphan"
    )


class Postulacion(db.Model):
    __tablename__ = "postulaciones"

    id = db.Column(db.Integer, primary_key=True)
    vacante_id = db.Column(db.Integer, db.ForeignKey("vacantes.id"), nullable=False)
    nombre = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), nullable=False)
    telefono = db.Column(db.String(30), nullable=False)
    cv_filename = db.Column(db.String(255), nullable=False)
    fecha_postulacion = db.Column(db.DateTime, default=datetime.utcnow)
    estado = db.Column(db.String(30), default="Recibida", nullable=False)

    __table_args__ = (
        UniqueConstraint("vacante_id", "email", name="uq_postulacion_vacante_email"),
    )
