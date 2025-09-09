from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib import messages
from django.conf import settings
from django.db.models import Count
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.core.mail import send_mail, EmailMultiAlternatives, mail_admins
from django.template.loader import render_to_string
import os
import json
import string
import random
import time
from datetime import date
from django.utils import timezone
from .models import Product, CustomUser, Promotion, Category, ProductView, CartItem, Cart, Order, OrderItem
from .forms import (
    ProductFilterForm, ContactForm, ProductForm, CustomLoginForm,
    CustomUserRegistrationForm, PromotionForm
)
from .utils import get_cart, generate_invoice_pdf
import logging
logger = logging.getLogger('django')
from django.core.mail import EmailMessage


def product_filter_view(request):
    form = ProductFilterForm(request.GET or None)
    products = Product.objects.all()

    cart = get_cart(request)
    cart_product_ids = [item.product.id for item in cart.items.all()] if cart else []

    if form.is_valid():
        if form.cleaned_data.get('name'):
            products = products.filter(name__icontains=form.cleaned_data['name'])
        if form.cleaned_data.get('category'):
            products = products.filter(category=form.cleaned_data['category'])
        if form.cleaned_data.get('suppliers'):
            products = products.filter(suppliers__in=form.cleaned_data['suppliers']).distinct()
        if form.cleaned_data.get('tags'):
            products = products.filter(tags__in=form.cleaned_data['tags']).distinct()
        price = form.cleaned_data.get('price')
        if price == '<50': products = products.filter(price__lt=50)
        if price == '50-100': products = products.filter(price__gte=50, price__lte=100)
        if price == '>100': products = products.filter(price__gt=100)
        stock = form.cleaned_data.get('stock')
        if stock == '0':
            products = products.filter(stock=0)
        elif stock == '1-50':
            products = products.filter(stock__gte=1, stock__lte=50)
        elif stock == '50-100':
            products = products.filter(stock__gte=50, stock__lte=100)
        elif stock == '100+':
            products = products.filter(stock__gt=100)

        available = form.cleaned_data.get('available')
        if available == 'yes': products = products.filter(available=True)
        if available == 'no': products = products.filter(available=False)

    logger.debug(f"Filtrare produse cu criterii: {form.cleaned_data if form.is_valid() else 'invalid form'}")
    messages.debug(request, f"Filtrare produse efectuata cu criterii: {form.cleaned_data if form.is_valid() else 'invalid form'}")

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        html = render_to_string('magazin/product_list.html', {'products': products})
        return JsonResponse({'html': html})

    return render(request, 'magazin/product_filter.html', {'form': form, 'products': products, 'cart_product_ids': cart_product_ids })

def contact_view(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data

            birth_date = data['data_nasterii']
            today = date.today()
            years = today.year - birth_date.year
            months = today.month - birth_date.month
            if today.day < birth_date.day:
                months -= 1
            if months < 0:
                years -= 1
                months += 12
            data['varsta'] = f"{years} ani și {months} luni"
            del data['data_nasterii'] 

            mesaj = data['mesaj'].replace('\n', ' ')
            mesaj = ' '.join(mesaj.split())
            data['mesaj'] = mesaj
            del data['confirm_email']

            mesaje_folder = os.path.join(settings.BASE_DIR, 'magazin', 'mesaje')
            os.makedirs(mesaje_folder, exist_ok=True)

            timestamp = int(time.time())
            filename = f"mesaj_{timestamp}.json"
            filepath = os.path.join(mesaje_folder, filename)

            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=4)

            logger.info(f"Mesaj contact salvat: {filename}")
            messages.info(request, f"Mesajul tău a fost trimis!")

            return render(request, 'magazin/contact_success.html', {'data': data})
        else:
            logger.error(f"Formular contact invalid: {form.errors}")
            messages.error(request, "Formularul de contact contine erori.")
    else:
        form = ContactForm()

    return render(request, 'magazin/contact.html', {'form': form})


def add_product_view(request):
    if not request.user.has_perm('magazin.add_product'):
        messages.error(request, f"Utilizatorul {request.user.username} nu are permisiunea de a adauga produse.")
        return render(request, 'magazin/403.html', status=403)

    if request.method == 'POST':
        form = ProductForm(request.POST)
        if form.is_valid():
            product = form.save(commit=False)
            product.stock = form.cleaned_data['stock']
            product.price = form.cleaned_data['price']
            product.available = form.cleaned_data.get('available', True)
            
            product.full_clean()
            
            product.save()
            form.save_m2m()  
            
            logger.info(f"Produs adăugat: {product.name}")
            return render(request, 'magazin/product_success.html', {'product_name': product.name})
        else:
            messages.error(request, "Formularul pentru produs conține erori.")
    else:
        form = ProductForm()

    return render(request, 'magazin/add_product.html', {'form': form})


def generate_code(length=20):
    return ''.join(random.choice(string.ascii_letters + string.digits) for _ in range(length))

def register_view(request):
    if request.method == "POST":
        form = CustomUserRegistrationForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data.get("username")
            email = form.cleaned_data.get("email")
            
            logger.debug(f"Incercare inregistrare: {username} / {email}")
            messages.debug(request, f"Incercare inregistrare pentru {username}")

            if username.lower() == "admin":
                messages.error(request, "Nu ai voie sa folosesti acest username.")
                messages.warning(request, "Username restrictionat detectat")
                logger.warning(f"Incercare neautorizată de a folosi username 'admin' de la email {email}")
                return render(request, "magazin/register.html", {"form": form})

            user = form.save(commit=False)
            user.cod = generate_code()
            user.email_confirmat = False
            user.save()
            logger.info(f"User inregistrat: {username}")
            messages.info(request, f"Cont creat cu succes pentru {username}")

            confirm_url = request.build_absolute_uri(f"/confirma_mail/{user.cod}/")
            logo_url = request.build_absolute_uri("/static/magazin/logo.jpg")

            try:
                message = render_to_string("magazin/email_confirmare.html", {
                    "user": user,
                    "confirm_url": confirm_url,
                    "logo_url": logo_url
                })

                send_mail(
                    subject="Confirmare inregistrare",
                    message="",                
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[user.email],
                    html_message=message,
                    fail_silently=False         
                )
                logger.info(f"Email confirmare trimis pentru {username}")
                messages.success(request, f"Email de confirmare trimis către {user.email}")

            except Exception as e:
                logger.error(f"Eroare trimitere email pentru {username}: {e}", exc_info=True)
                messages.error(request, f"Eroare trimitere email pentru {username}")
                subject = "Eroare la trimiterea emailului de confirmare"
                text = f"A apărut o eroare: {str(e)}"
                html = f"<div style='background-color:red;color:white;padding:10px;'><h1>Eroare!</h1><p>{str(e)}</p></div>"
                mail_admins(subject, text, html)

            return render(request, "magazin/register_success.html", {"user": user})
        else:
            logger.error(f"Formular inregistrare invalid: {form.errors}")
            messages.error(request, "Formularul de înregistrare conține erori.")
    else:
        form = CustomUserRegistrationForm()

    return render(request, "magazin/register.html", {"form": form})


def custom_login_view(request):
    if request.user.is_authenticated:
        return redirect('profile') 

    if request.method == 'POST':
        form = CustomLoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            remember_me = form.cleaned_data.get('remember_me', False)

            user = authenticate(request, username=username, password=password)
            if user is not None:
                if user.blocat:
                    messages.error(request, "Contul dumneavoastră a fost blocat. Nu puteti sa va logati.")
                    logger.warning(f"Login refuzat pentru {username} - cont blocat")
                    return redirect('login')

                if not user.email_confirmat:
                    messages.error(request, "Trebuie sa confirmati e-mailul inainte de autentificare.")
                    logger.warning(f"Login refuzat pentru {username} - email neconfirmat")
                    return redirect('login')
                
                login(request, user)
                messages.success(request, f"Login reusit pentru {username}")
                logger.info(f"Login reusit: {username}")

                if remember_me:
                    request.session.set_expiry(86400)  
                else:
                    request.session.set_expiry(0)  

                return redirect('profile')
            else:
                logger.warning(f"Login esuat pentru {username}")
    else:
        form = CustomLoginForm()

    return render(request, 'magazin/login.html', {'form': form})


def custom_logout_view(request):
    username = request.user.username if request.user.is_authenticated else "anonim"
    logout(request)
    logger.info(f"User delogat: {username}")
    return redirect('login')


@login_required
def profile_view(request):
    user = request.user
    request.session['user_data'] = {
        'username': user.username,
        'email': user.email,
        'first_name': user.first_name,
        'last_name': user.last_name,
        'phone_number': getattr(user, 'phone_number', ''),
        'address': getattr(user, 'address', ''),
        'city': getattr(user, 'city', ''),
        'birth_date': getattr(user, 'birth_date', '').isoformat() if getattr(user, 'birth_date', None) else '',
        'gender': getattr(user, 'gender', ''),
    }
    logger.debug(f"Profil accesat: {user.username}")
    messages.debug(request, f"Profil accesat pentru {user.username}")
    return render(request, 'magazin/profile.html', {'user': user})


def custom_password_change_view(request):
    if request.method == 'POST':
        form = PasswordChangeForm(user=request.user, data=request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)  
            messages.success(request, "Parola a fost schimbată cu succes!")
            logger.info(f"Parola schimbată pentru: {request.user.username}")
            return redirect('profile')
        else:
            logger.error(f"Eroare schimbare parola: {form.errors}")
            messages.error(request, "Eroare la schimbarea parolei.")
    else:
        form = PasswordChangeForm(user=request.user)
    return render(request, 'magazin/password_change.html', {'form': form})


def confirma_mail_view(request, cod):
    user = get_object_or_404(CustomUser, cod=cod)
    user.email_confirmat = True
    user.cod = None 
    user.save()
    logger.info(f"Email confirmat pentru: {user.username}")
    messages.success(request, f"Email confirmat pentru {user.username}")
    return render(request, "magazin/email_confirmat.html", {"user": user})


def send_promotions_view(request):
    if request.method == "POST":
        form = PromotionForm(request.POST)
        if form.is_valid():
            promotion = form.save()
            min_views = int(request.POST.get('min_views', 1))
            logger.info(f"Promotie creata: {promotion.name}, K={min_views}")
            messages.success(request, f"Promotie creata: {promotion.name}")

            for category in promotion.categories.all():
                user_ids = (
                    ProductView.objects
                    .filter(product__category=category)
                    .values('user')
                    .annotate(total_views=Count('id'))
                    .filter(total_views__gte=min_views)
                    .values_list('user', flat=True)
                )
                users = CustomUser.objects.filter(id__in=user_ids)
                if not users.exists():
                    logger.warning(f"Niciun user cu K={min_views} vizualizări pentru categoria {category.name}")
                    messages.warning(request, f"Niciun utilizator eligibil pentru promoția la categoria {category.name}")

                for user in users:
                    try:
                        html_message = render_to_string(
                            f"magazin/promo_email_{category.slug}.html",
                            {
                                "user": user,
                                "promotion": promotion,
                                "expiration_date": promotion.expiration_date,
                                "logo_url": request.build_absolute_uri("/static/magazin/logo.jpg"),
                            }
                        )

                        email = EmailMultiAlternatives(
                            subject=promotion.subject,
                            body=promotion.message,
                            from_email=settings.DEFAULT_FROM_EMAIL,
                            to=[user.email],
                        )
                        email.attach_alternative(html_message, "text/html")
                        email.send(fail_silently=False)
                        logger.info(f"Email promo trimis catre: {user.username} ({user.email})")
                        messages.info(request, f"Email promo trimis către {user.username}")

                    except Exception as e:
                        logger.error(f"Eroare trimitere promo către {user.username}: {e}", exc_info=True)
                        messages.error(request, f"Eroare trimitere promo către {user.username}")

            return render(request, "magazin/promotii.html", {
                "success_message": "Promoțiile au fost trimise cu succes!",
                "form": PromotionForm(initial={"categories": Category.objects.all()})
            })
        else:
            logger.error(f"Formular promoție invalid: {form.errors}")
            messages.error(request, "Formular promoție invalid.")
    else:
        form = PromotionForm(initial={"categories": Category.objects.all()})
        logger.debug("Formular promoții afișat cu toate categoriile selectate")
        messages.debug(request, "Formular promoții afișat")

    return render(request, "magazin/promotii.html", {"form": form})


def custom_permission_denied_view(request, exception=None):
    context = {
        'titlu': "Acces interzis",
        'mesaj_personalizat': str(exception) if exception else ""
    }
    messages.error(request, "Acces interzis la această pagină.")
    return render(request, 'magazin/403.html', context, status=403)


def home_view(request):
    products = Product.objects.filter(available=True)  

    cart = get_cart(request)
    cart_product_ids = [item.product.id for item in cart.items.all()] if cart else []

    messages.info(request, f"Sunt afișate {products.count()} produse disponibile")
    return render(request, 'magazin/home.html', {'products': products, 'cart_product_ids': cart_product_ids })


@login_required
def oferta_click(request):
    request.session['vizualizeaza_oferta'] = True
    messages.success(request, "Permisiunea de vizualizare ofertă a fost acordată temporar!")
    return redirect('oferta_page')


def oferta_page(request):
    if not request.user.is_authenticated or not request.session.get('vizualizeaza_oferta'):
        messages.error(request, "Nu ai voie să vizualizezi oferta!")
        return render(request, 'magazin/403.html', context={
            'titlu': 'Eroare afișare ofertă',
            'mesaj_personalizat': 'Nu ai voie să vizualizezi oferta'
        }, status=403)

    messages.success(request, "Vizualizare ofertă permisă")
    return render(request, 'magazin/oferta.html')

def product_detail_view(request, pk):
    product = get_object_or_404(Product, pk=pk)
    cart = get_cart(request)

    try:
        cart_item = CartItem.objects.get(cart=cart, product=product)
        in_cart = True
    except CartItem.DoesNotExist:
        cart_item = None
        in_cart = False

    return render(request, 'magazin/product_detail.html', {
        'product': product,
        'in_cart': in_cart,
        'cart_item': cart_item
    })

def category_detail_view(request, pk):
    category = get_object_or_404(Category, pk=pk)
    products = category.products.filter(available=True)
    return render(request, 'magazin/category_detail.html', {
        'category': category,
        'products': products
    })

def promotion_detail_view(request, pk):
    promotion = get_object_or_404(Promotion, pk=pk)
    return render(request, 'magazin/promotion_detail.html', {'promotion': promotion})

def add_to_cart(request, product_id):
    cart = get_cart(request)
    product = get_object_or_404(Product, id=product_id)
    cart_item, created = CartItem.objects.get_or_create(cart=cart, product=product)
    
    if created:
        if product.stock >= 1:
            messages.success(request, f"{product.name} a fost adăugat în coș.")
        else:
            cart_item.delete()
            messages.warning(request, f"Nu mai sunt suficiente produse în stoc.")
    else:
        if cart_item.quantity < product.stock:
            cart_item.quantity += 1
            cart_item.save()
            messages.success(request, f"{product.name} a fost adăugat în coș.")
        else:
            messages.warning(request, f"Nu mai sunt suficiente produse în stoc.")
    
    return redirect('cart_detail')


def increase_quantity(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id, cart=get_cart(request))
    if cart_item.quantity < cart_item.product.stock:
        cart_item.quantity += 1
        cart_item.save()
    else:
        messages.warning(request, "Stoc insuficient!")
    return redirect('cart_detail')


def decrease_quantity(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id, cart=get_cart(request))
    if cart_item.quantity > 1:
        cart_item.quantity -= 1
        cart_item.save()
    else:
        cart_item.delete() 
    return redirect('cart_detail')


def remove_from_cart(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id, cart=get_cart(request))
    cart_item.delete()
    return redirect('cart_detail')


def update_quantity(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id, cart=get_cart(request))
    try:
        quantity = int(request.POST.get('quantity', 1))
    except ValueError:
        quantity = 1

    if quantity <= 0:
        cart_item.delete()
    elif quantity <= cart_item.product.stock:
        cart_item.quantity = quantity
        cart_item.save()
    else:
        messages.warning(request, "Cantitatea depășește stocul disponibil.")
    return redirect('cart_detail')


def cart_detail(request):
    cart = get_cart(request)
    items = cart.items.select_related('product')
    total = sum(item.product.price * item.quantity for item in items)

    for item in items:
        item.total = item.product.price * item.quantity

    return render(request, 'magazin/cart_detail.html', {
        'cart': cart,
        'items': items,
        'total': total
    })


@login_required
def place_order(request):
    cart_items = CartItem.objects.filter(cart__user=request.user)

    if not cart_items.exists():
        return redirect("cart_detail") 

    order = Order.objects.create(user=request.user)

    for item in cart_items:
        OrderItem.objects.create(
            order=order,
            product=item.product,
            quantity=item.quantity,
            price=item.product.price,
        )

    cart_items.delete()

    pdf_path = generate_invoice_pdf(order)

    filename = os.path.basename(pdf_path)  

    email = EmailMessage(
        subject=f"Factura comanda #{order.id}",
        body="Mulțumim pentru comandă! Găsiți factura atașată acestui email.",
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[request.user.email],
    )
    with open(pdf_path, "rb") as f:
        email.attach(filename, f.read(), "application/pdf")

    email.send()

    return render(request, "magazin/order_detail.html", {"order": order})


@login_required
def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, 'magazin/order_detail.html', {'order': order})
