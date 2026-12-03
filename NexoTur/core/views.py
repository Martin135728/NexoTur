from datetime import timedelta
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, render,redirect 
from django.utils import timezone
from .models import Experiencia, Categoria, Reserva
from django.db.models import Q
from rest_framework import generics
from rest_framework.permissions import AllowAny
from .serializers import ExperienciaSerializer

class ExperienciaListAPIView(generics.ListAPIView):
    serializer_class = ExperienciaSerializer
    permission_classes = [AllowAny]
    http_method_names = ['get']

    def get_queryset(self):
        queryset = Experiencia.objects.all()
        categoria = self.request.query_params.get('categoria')
        if categoria:
            if categoria.isdigit():
                queryset = queryset.filter(categorias__id=int(categoria)).distinct()
            else:
                queryset = queryset.filter(categorias__nombre__icontains=categoria).distinct()
        return queryset

class ExperienciaDetailAPIView(generics.RetrieveAPIView):
    queryset = Experiencia.objects.all()
    serializer_class = ExperienciaSerializer
    permission_classes = [AllowAny]
    http_method_names = ['get']

def presentacion(request):
    return render(request, 'core/presentacion.html')

def login_view(request):
    return render(request, 'core/login.html')

def detalle_experiencia(request, experiencia_id):
    experiencia = Experiencia.objects.get(id=experiencia_id)
    context = {
        'experiencia': experiencia
    }
    return render(request, 'core/detalle.html', context)

def calcular_precio(experiencia, cantidad_participantes):
    return experiencia.precio * cantidad_participantes

def catalogo(request):
    experiencias = Experiencia.objects.all()
    categorias = Categoria.objects.all()

    query = request.GET.get('q', '').strip()
    proximas = request.GET.get('proximas')          # Devuelve 'on' si está marcado, o None
    disponibles = request.GET.get('disponibles')    # Devuelve 'on' si está marcado, o None
    ubicacion = request.GET.get('ubicacion', '').strip()
    fecha = request.GET.get('fecha', '').strip()
    categorias_seleccionadas = request.GET.getlist('categoria')

    if query:
        experiencias = experiencias.filter(
            Q(nombre__icontains=query) | Q(descripcion__icontains=query)
        )

    if proximas:
        hoy = timezone.localdate()
        limite_14_dias = hoy + timedelta(days=14)
        experiencias = experiencias.filter(fecha__range=[hoy, limite_14_dias])

    if disponibles:
        experiencias = experiencias.filter(cupos_disponibles__gt=0)

    if ubicacion:
        experiencias = experiencias.filter(ubicacion__icontains=ubicacion)

    if fecha:
        experiencias = experiencias.filter(fecha=fecha)

    if categorias_seleccionadas:
        experiencias = experiencias.filter(categorias__id__in=categorias_seleccionadas).distinct()
  
    context = {
        'experiencias': experiencias,
        'categorias': categorias,
        'categorias_seleccionadas': categorias_seleccionadas,
    }

    return render(request, 'core/catalogo.html', context)

@login_required
def reserva(request, experiencia_id):
    experiencia = get_object_or_404(Experiencia, id=experiencia_id)

    if request.method == 'POST':
        try:
            cantidad = int(request.POST.get('cantidad_participantes', 1))
        except (TypeError, ValueError):
            messages.error(request, 'Ingresa una cantidad de cupos válida.')
            return render(request, 'core/reserva.html', {'experiencia': experiencia})

        telefono = request.POST.get('telefono', '').strip()
        nombre_usuario = request.user.get_full_name() or request.user.username

        if cantidad < 1:
            messages.error(request, 'Debes reservar al menos 1 cupo.')
            return render(request, 'core/reserva.html', {'experiencia': experiencia})

        with transaction.atomic():
            exp = Experiencia.objects.select_for_update().get(id=experiencia.id)

            if cantidad > exp.cupos_disponibles:
                messages.error(request, f'Solo quedan {exp.cupos_disponibles} cupos disponibles.')
                return render(request, 'core/reserva.html', {'experiencia': exp})

            Reserva.objects.create(
                usuario=request.user,
                experiencia=exp,
                nombre=nombre_usuario,
                correo=request.user.email or '',
                telefono=telefono,
                cantidad_participantes=cantidad,
            )

            exp.cupos_disponibles -= cantidad
            exp.save(update_fields=['cupos_disponibles'])

        messages.success(
            request,
            f'Reserva guardada a nombre de {nombre_usuario} por {cantidad} cupo(s).'
        )
        return redirect('detalle', experiencia_id=exp.id)

    context = {
        'experiencia': experiencia,
    }
    return render(request, 'core/reserva.html', context)

@login_required
def mis_reservas(request):
    reservas = (
        Reserva.objects.filter(usuario=request.user)
        .select_related('experiencia')
        .order_by('-fecha_reserva', '-id')
    )
    return render(request, 'core/mis_reservas.html', {'reservas': reservas})


@login_required
def cancelar_reserva(request, reserva_id):
    if request.method == 'POST':
        with transaction.atomic():
            reserva_obj = get_object_or_404(
                Reserva.objects.select_related('experiencia'),
                id=reserva_id,
                usuario=request.user,
            )
            if reserva_obj.estado != Reserva.Estado.CANCELADA:
                exp = Experiencia.objects.select_for_update().get(id=reserva_obj.experiencia_id)
                exp.cupos_disponibles += reserva_obj.cantidad_participantes
                exp.save(update_fields=['cupos_disponibles'])

                reserva_obj.estado = Reserva.Estado.CANCELADA
                reserva_obj.save(update_fields=['estado'])
                messages.success(request, 'Reserva cancelada y cupos devueltos.')
    return redirect('mis_reservas')