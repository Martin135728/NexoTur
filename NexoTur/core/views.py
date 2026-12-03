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
from drf_spectacular.utils import extend_schema

#imports para uso de API de clima
import requests, json, urllib.request, urllib.parse

def interpretar_codigo_clima(codigo):
    codigos_wmo = {
        0: ("Despejado", "bi-sun-fill"),
        1: ("Mayormente despejado", "bi-sun"),
        2: ("Parcialmente nublado", "bi-cloud-sun-fill"),
        3: ("Nublado", "bi-clouds-fill"),
        45: ("Niebla", "bi-cloud-fog2-fill"),
        48: ("Niebla con escarcha", "bi-cloud-fog2-fill"),
        51: ("Llovizna ligera", "bi-cloud-drizzle-fill"),
        53: ("Llovizna moderada", "bi-cloud-drizzle-fill"),
        55: ("Llovizna intensa", "bi-cloud-drizzle-fill"),
        61: ("Lluvia ligera", "bi-cloud-rain-fill"),
        63: ("Lluvia moderada", "bi-cloud-rain-fill"),
        65: ("Lluvia intensa", "bi-cloud-rain-heavy-fill"),
        71: ("Nieve ligera", "bi-snow"),
        73: ("Nieve moderada", "bi-snow"),
        75: ("Nieve intensa", "bi-snow2"),
        80: ("Chubascos ligeros", "bi-cloud-rain"),
        81: ("Chubascos moderados", "bi-cloud-rain-heavy"),
        82: ("Chubascos violentos", "bi-cloud-rain-heavy-fill"),
        95: ("Tormenta eléctrica", "bi-cloud-lightning-rain-fill"),
        96: ("Tormenta con granizo", "bi-cloud-lightning-rain-fill"),
        99: ("Tormenta fuerte con granizo", "bi-cloud-lightning-rain-fill"),
    }
    return codigos_wmo.get(codigo, ("Condición variable", "bi-cloud-sun"))

def obtener_pronostico_experiencia(experiencia):
    if experiencia.latitud is None or experiencia.longitud is None:
        return None, None

    hoy = timezone.localdate()
    dias_restantes = (experiencia.fecha - hoy).days

    if dias_restantes < 0 or dias_restantes > 14:
        return None, None

    params = urllib.parse.urlencode({
        "latitude": str(experiencia.latitud),
        "longitude": str(experiencia.longitud),
        "daily": "weather_code,temperature_2m_max,temperature_2m_min",
        "timezone": "auto",
        "forecast_days": 14,
    })
    url = f"https://api.open-meteo.com/v1/forecast?{params}"

    try:
        req = urllib.request.Request(url, headers={"User-Agent": "NexoTur/1.0"})
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode("utf-8"))

        daily = data.get("daily", {})
        fechas = daily.get("time", [])
        fecha_objetivo = experiencia.fecha.strftime("%Y-%m-%d")

        if fecha_objetivo not in fechas:
            return None, "No hay información meteorológica disponible para la fecha seleccionada."

        idx = fechas.index(fecha_objetivo)
        temp_min = daily["temperature_2m_min"][idx]
        temp_max = daily["temperature_2m_max"][idx]
        codigo_wmo = daily["weather_code"][idx]
        descripcion, icono = interpretar_codigo_clima(codigo_wmo)

        clima = {
            "temp_min": temp_min,
            "temp_max": temp_max,
            "condicion": descripcion,
            "icono": icono,
            "fecha": experiencia.fecha,
        }
        return clima, None

    except Exception:
        return None, "El servicio meteorológico no está disponible en este momento."

@extend_schema(
    summary="Listar experiencias turísticas",
    description="Retorna el catálogo completo de experiencias disponibles en NexoTur en formato JSON.",
)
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

@extend_schema(
    summary="Detalle de una experiencia turística",
    description="Retorna la información detallada de una experiencia específica según su ID.",
)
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
    clima, error_clima = obtener_pronostico_experiencia(experiencia)
    context = {
        'experiencia': experiencia,
        'clima': clima,
        'error_clima': error_clima,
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

    categorias_validas = [c for c in categorias_seleccionadas if c.isdigit()]
    if categorias_validas:
        experiencias = experiencias.filter(categorias__id__in=categorias_validas).distinct()
  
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
            reserva_obj = get_object_or_404(Reserva.objects.select_related('experiencia'),id=reserva_id,usuario=request.user,)
            if reserva_obj.estado != Reserva.Estado.CANCELADA:
                exp = Experiencia.objects.select_for_update().get(id=reserva_obj.experiencia_id)
                exp.cupos_disponibles += reserva_obj.cantidad_participantes
                exp.save(update_fields=['cupos_disponibles'])

                reserva_obj.estado = Reserva.Estado.CANCELADA
                reserva_obj.save(update_fields=['estado'])
                messages.success(request, 'Reserva cancelada y cupos devueltos.')
    return redirect('mis_reservas')