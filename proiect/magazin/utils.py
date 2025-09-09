from django.utils import timezone
from .models import ProductView, Cart
from io import BytesIO
from django.conf import settings
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from django.urls import reverse
import os
import time

def add_product_view(user, product, max_views=5):
    obj, created = ProductView.objects.update_or_create(
        user=user,
        product=product,
        defaults={'viewed_at': timezone.now()}
    )

    user_views = ProductView.objects.filter(user=user).order_by('-viewed_at')

    if user_views.count() > max_views:
        for view in user_views[max_views:]:
            view.delete()

def get_cart(request):
    if request.user.is_authenticated:
        cart, created = Cart.objects.get_or_create(user=request.user)
    else:
        if not request.session.session_key:
            request.session.create()
        cart, created = Cart.objects.get_or_create(session_key=request.session.session_key)
    return cart


def generate_invoice_pdf(order):
    facturi_dir = os.path.join(settings.BASE_DIR, "temporar-facturi", order.user.username)
    os.makedirs(facturi_dir, exist_ok=True)

    timestamp = int(time.time())
    filename = f"factura-{timestamp}.pdf"
    filepath = os.path.join(facturi_dir, filename)

    p = canvas.Canvas(filepath, pagesize=A4)
    width, height = A4
    y = height - 50

    p.setFont("Helvetica-Bold", 16)
    p.drawString(50, y, f"Factura #{order.id}")
    y -= 30

    p.setFont("Helvetica", 12)
    p.drawString(50, y, f"Data: {order.created_at.strftime('%d.%m.%Y %H:%M')}")
    y -= 20

    user = order.user
    p.drawString(50, y, f"Client: {user.first_name} {user.last_name}")
    y -= 20
    p.drawString(50, y, f"Email: {user.email}")
    y -= 20
    if hasattr(user, 'address'):
        p.drawString(50, y, f"Adresa: {user.address}, {user.city}")
        y -= 20

    p.drawString(50, y, f"Contact administrator: {settings.DEFAULT_FROM_EMAIL}")
    y -= 40

    p.setFont("Helvetica-Bold", 12)
    p.drawString(50, y, "Produse:")
    y -= 20
    p.setFont("Helvetica", 10)

    total_cantitate = 0
    total_pret = 0

    for item in order.items.all():
        product = item.product
        link = settings.SITE_URL + reverse("product_detail", args=[product.id])
        text = f"{product.name} | {product.description[:50]}... | {item.quantity} x {item.price:.2f} RON"
        p.drawString(50, y, text)
        y -= 15
        p.setFillColorRGB(0, 0, 1)
        p.drawString(60, y, link)
        p.setFillColorRGB(0, 0, 0)
        y -= 25

        total_cantitate += item.quantity
        total_pret += item.quantity * item.price

    y -= 20
    p.setFont("Helvetica-Bold", 12)
    p.drawString(50, y, f"Total produse: {total_cantitate}")
    y -= 20
    p.drawString(50, y, f"Preț final: {total_pret:.2f} RON")

    p.showPage()
    p.save()

    return filepath  