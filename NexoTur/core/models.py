from django.db import models

# Create your models here.

class Categoria(models.Model):
    nombre = models.CharField(max_length=200)
    descripcion = models.TextField()
    def __str__(self):
        return self.nombre

class Experiencia(models.Model):
    precio = models.IntegerField()
    imagen = models.URLField()
    nombre = models.CharField(max_length=200)
    descripcion = models.TextField()
    ubicacion = models.CharField(max_length=200)
    fecha = models.DateField()
    cupos_disponibles = models.IntegerField()
    categorias = models.ManyToManyField(Categoria, related_name='experiencias')

    def __str__(self):
        return self.nombre

class Reserva(models.Model):
    nombre = models.CharField(max_length=200)
    correo = models.EmailField()
    telefono = models.CharField(max_length=20)
    fecha_reserva = models.DateField()
    categoria = models.ForeignKey(Experiencia, on_delete=models.CASCADE)

    def __str__(self):
        return self.nombre