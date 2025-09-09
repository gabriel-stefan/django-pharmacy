from django.db import models
from django.contrib.auth.models import AbstractUser
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone

class Category(models.Model):
    name = models.CharField(max_length=50)
    description = models.TextField(blank=True)
    slug = models.SlugField(unique=True)

    def __str__(self):
        return self.name  

class Supplier(models.Model):
    name = models.CharField(max_length=100)
    contact_email = models.EmailField()
    phone_number = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return self.name


class Tag(models.Model):
    name = models.CharField(max_length=30)
    slug = models.SlugField(unique=True)

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.IntegerField()
    available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='products')
    suppliers = models.ManyToManyField(Supplier, related_name='products', blank=True)
    tags = models.ManyToManyField(Tag, related_name='products', blank=True)  

    def clean(self):
        if self.stock is not None and self.stock <= 0 and self.available:
            raise ValidationError("Un produs fara stoc nu poate fi setat ca si disponibil!")

    def __str__(self):
        return self.name


class Discount(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='discounts')
    name = models.CharField(max_length=50)
    percentage = models.FloatField()
    start_date = models.DateField()
    end_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - {self.percentage}%"


class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='products/', blank=True, null=True)
    alt_text = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return f"Image for {self.product.name} - {self.alt_text or 'No description'}"

class Prospect(models.Model):
    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name='prospect')
    indications = models.TextField()
    dosage = models.TextField()
    side_effects = models.TextField(blank=True)
    contraindications = models.TextField(blank=True)
    storage = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return f"Prospect for {self.product.name}"

class CustomUser(AbstractUser):
    phone_number = models.CharField(max_length=15, blank=True, verbose_name="Numar de telefon")
    address = models.CharField(max_length=255, blank=True, verbose_name="Adresa")
    city = models.CharField(max_length=50, blank=True, verbose_name="Oras")
    birth_date = models.DateField(null=True, blank=True, verbose_name="Data nasterii")
    gender = models.CharField(
        max_length=10,
        choices=[('male', 'Masculin'), ('female', 'Feminin'), ('other', 'Altul')],
        blank=True,
        verbose_name="Gen"
    )
    loyalty_points = models.PositiveIntegerField(default=0, verbose_name="Puncte loialitate")
    newsletter_subscribed = models.BooleanField(default=False)
    cod = models.CharField(max_length=100, blank=True, null=True)
    email_confirmat = models.BooleanField(default=False)
    blocat = models.BooleanField(default=False, verbose_name="Cont blocat") 

    def __str__(self):
        return f"{self.username} ({self.email})"

class ProductView(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    product = models.ForeignKey('Product', on_delete=models.CASCADE)
    viewed_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-viewed_at']
        unique_together = ('user', 'product')

    def __str__(self):
        return f"{self.user.username} viewed {self.product.name} at {self.viewed_at}"

class Promotion(models.Model):
    name = models.CharField(max_length=100, verbose_name="Nume promotie")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Data creare")
    expiration_date = models.DateTimeField(verbose_name="Data expirare")
    
    subject = models.CharField(max_length=200, verbose_name="Subiect email")
    message = models.TextField(verbose_name="Mesaj email")
    
    description = models.TextField(blank=True, verbose_name="Descriere promotie")
    categories = models.ManyToManyField('Category', related_name='promotions', blank=True, verbose_name="Categorii vizate")
    
    active = models.BooleanField(default=True, verbose_name="Activa")

    def __str__(self):
        return f"{self.name} - expira la {self.expiration_date.date()}"
    
    class Meta:
        ordering = ['-created_at']

class Cart(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True, blank=True,
        related_name="carts"
    )
    session_key = models.CharField(max_length=40, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def total_items(self):
        return sum(item.quantity for item in self.items.all())

    def total_price(self):
        return sum(item.quantity * item.product.price for item in self.items.all())

    def __str__(self):
        if self.user:
            return f"Cart (User: {self.user.username})"
        return f"Cart (Session: {self.session_key})"


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, related_name="items", on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        unique_together = ("cart", "product")

    def subtotal(self):
        return self.quantity * self.product.price

    def __str__(self):
        return f"{self.product.name} x {self.quantity}"
    
class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'În așteptare'),
        ('processing', 'În procesare'),
        ('shipped', 'Expediată'),
        ('completed', 'Finalizată'),
        ('canceled', 'Anulată'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    def __str__(self):
        return f"Comanda #{self.id} - {self.user.username}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name="items", on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)  

    def subtotal(self):
        return self.quantity * self.price

    def __str__(self):
        return f"{self.product.name} x {self.quantity}"

