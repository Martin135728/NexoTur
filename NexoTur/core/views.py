from django.shortcuts import render

def presentacion(request):
    return render(request, 'core/presentacion.html')