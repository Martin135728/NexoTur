from django.shortcuts import render

def presentacion(request):
    return render(request, 'core/presentacion.html')


def catalogo(request):
    return render(request, 'core/catalogo.html')