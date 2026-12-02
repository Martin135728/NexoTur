from django.db import models
from django.conf import settings
from django.utils import timezone

class Categoria(models.Model):
    nombre = models.CharField(max_length=200)
    descripcion = models.TextField()
    def __str__(self):
        return self.nombre

class Experiencia(models.Model):
    precio = models.PositiveIntegerField()
    imagen = models.URLField()
    nombre = models.CharField(max_length=200)
    descripcion = models.TextField()
    ubicacion = models.CharField(max_length=200)
    latitud = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitud = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    fecha = models.DateField()
    cupos_disponibles = models.PositiveIntegerField()
    categorias = models.ManyToManyField(Categoria, related_name='experiencias')
    cupos_maximos = models.PositiveIntegerField(default=20)
    duracion = models.PositiveIntegerField()

    def __str__(self):
        return self.nombre

class Reserva(models.Model):
    nombre = models.CharField(max_length=200)
    correo = models.EmailField()
    telefono = models.CharField(max_length=20)
    fecha_reserva = models.DateField()
    cantidad_participantes = models.PositiveIntegerField()
    costo_total = models.PositiveIntegerField()

    class Estado(models.TextChoices):
        CONFIRMADA = 'CONFIRMADA', 'Confirmada'
        CANCELADA = 'CANCELADA', 'Cancelada'

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reservas',
        null=True,
        blank=True,
    )
    estado = models.CharField(
        max_length=20,
        choices=Estado.choices,
        default=Estado.CONFIRMADA,
    )
    def save(self, *args, **kwargs):
        if self.experiencia_id and self.cantidad_participantes:
            self.costo_total = self.experiencia.precio * self.cantidad_participantes
        if not self.fecha_reserva:
            self.fecha_reserva = timezone.localdate()
        super().save(*args, **kwargs)
    def __str__(self):
        return self.nombre