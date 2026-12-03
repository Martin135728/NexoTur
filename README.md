# NexoTur - Certamen 3

Plataforma web desarrollada en Django para la gestión y promoción turística.

## Integrantes del equipo
*Lucas Millan
*Jasson Bugueño
*Martín Solis

## Requisitos e instalación local
1. Crear entorno virtual: `python -m venv venv`
2. Activar entorno virtual: `.\venv\Scripts\Activate`
3. Instalar dependencias: `pip install -r requirements.txt`
4. Ejecutar migraciones (dentro de la carpeta `NexoTur`): `python manage.py migrate`
5. Ejecutar: `python manage.py loaddata catalogo.json` dentro de la carpeta ./NexoTur/NexoTur/
6. Iniciar servidor: `python manage.py runserver`
