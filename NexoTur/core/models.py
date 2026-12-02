from django.db import models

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
    fecha = models.DateField()
    cupos_disponibles = models.PositiveIntegerField()
    categorias = models.ManyToManyField(Categoria, related_name='experiencias')
    cupos_maximos = models.PositiveBigIntegerField()
    duracion = models.PositiveBigIntegerField()

    def __str__(self):
        return self.nombre

class Reserva(models.Model):
    nombre = models.CharField(max_length=200)
    correo = models.EmailField()
    telefono = models.CharField(max_length=20)
    fecha_reserva = models.DateField()
    categoria = models.ForeignKey(Experiencia, on_delete=models.CASCADE)
    cantidad_participantes = models.PositiveBigIntegerField()
    costo_total = int(cantidad_participantes*Experiencia.precio)

    def __str__(self):
        return self.nombre