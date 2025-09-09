from django import forms
from .models import Category, Supplier, Tag, Product, CustomUser, Promotion
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from datetime import date
import re

PRICE_CHOICES = [
    ('', 'Toate preturile'),
    ('<50', 'Sub 50 RON'),
    ('50-100', '50-100 RON'),
    ('>100', 'Peste 100 RON'),
]

STOCK_CHOICES = [
    ('', 'Toate stocurile'),
    ('0', 'Stoc 0'),
    ('1-50', '1-50'),
    ('50-100', '50-100'),
    ('>100', '100+'),
]

AVAILABILITY_CHOICES = [
    ('', 'Toate'),
    ('Da', 'Disponibil'),
    ('Nu', 'Indisponibil'),
]

class ProductFilterForm(forms.Form):
    name = forms.CharField(required=False, label='Nume produs')
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(), required=False, empty_label="Toate categoriile"
    )
    suppliers = forms.ModelMultipleChoiceField(
        queryset=Supplier.objects.all(), required=False, label="Furnizori"
    )
    tags = forms.ModelMultipleChoiceField(
        queryset=Tag.objects.all(), required=False, label="Tag-uri"
    )
    price = forms.ChoiceField(choices=PRICE_CHOICES, required=False, label="Pret")
    stock = forms.ChoiceField(choices=STOCK_CHOICES, required=False, label="Stoc")
    available = forms.ChoiceField(choices=AVAILABILITY_CHOICES, required=False, label="Disponibilitate")


TIP_MESAJ_CHOICES = [
    ('reclamatie', 'Reclamatie'),
    ('intrebare', 'Intrebare'),
    ('review', 'Review'),
    ('cerere', 'Cerere'),
    ('programare', 'Programare'),
]

def validate_capital_and_letters(value):
    if value:
        if not re.match(r'^[A-Z][a-zA-Z ]*$', value):
            raise ValidationError(
                'Trebuie sa inceapa cu litera mare si sa contina doar litere si spatii.'
            )

class ContactForm(forms.Form):
    nume = forms.CharField(
        max_length=10,
        required=True,
        label="Nume",
        validators=[validate_capital_and_letters]
    )
    prenume = forms.CharField(
        max_length=50,
        required=False,
        label="Prenume",
        validators=[validate_capital_and_letters]
    )
    data_nasterii = forms.DateField(
        required=True,
        widget=forms.DateInput(attrs={'type': 'date'}),
        label="Data nasterii"
    )
    email = forms.EmailField(required=True, label="E-mail")
    confirm_email = forms.EmailField(required=True, label="Confirmare e-mail")
    tip_mesaj = forms.ChoiceField(
        choices=TIP_MESAJ_CHOICES,
        required=False,
        label="Tip mesaj"
    )
    subiect = forms.CharField(
        required=True,
        label="Subiect",
        validators=[validate_capital_and_letters]
    )
    minim_zile_asteptare = forms.IntegerField(
        min_value=1,
        required=False,
        label="Minim zile asteptare"
    )
    mesaj = forms.CharField(
        widget=forms.Textarea,
        required=True,
        label="Mesaj"
    )

    def clean(self):
        cleaned_data = super().clean()
        nume = cleaned_data.get("nume")
        prenume = cleaned_data.get("prenume")
        email = cleaned_data.get("email")
        confirm_email = cleaned_data.get("confirm_email")
        data_nasterii = cleaned_data.get("data_nasterii")
        mesaj = cleaned_data.get("mesaj")

        if mesaj:
            if not re.match(r'^[A-Z][a-zA-Z ]*', mesaj[0]):
                raise ValidationError("Mesajul trebuie sa inceaapa cu litera mare si sa contina doar litere si spatii.")


        if email and confirm_email and email != confirm_email:
            raise ValidationError("E-mail si confirmare e-mail trebuie sa coincida.")

        if data_nasterii:
            today = date.today()
            age = today.year - data_nasterii.year - (
                (today.month, today.day) < (data_nasterii.month, data_nasterii.day)
            )
            if age < 18:
                raise ValidationError("Trebuie sa fiti major pentru a trimite mesajul.")

        if mesaj:
            words = re.findall(r'\b\w+\b', mesaj)
            if len(words) < 5 or len(words) > 100:
                raise ValidationError("Mesajul trebuie sa contina intre 5 si 100 de cuvinte.")
            
            if re.search(r'https?://', mesaj):
                raise ValidationError("Mesajul nu poate contine linkuri.")

            if nume and words[-1] != nume:
                raise ValidationError("Ultimul cuvant al mesajului trebuie sa fie numele dvs (semnatura).")
            

class ProductForm(forms.ModelForm):
    stock_depozit1 = forms.IntegerField(
        min_value=0,
        label="Stoc depozit 1",
        help_text="Introduceti stocul din depozitul 1"
    )
    stock_depozit2 = forms.IntegerField(
        min_value=0,
        label="Stoc depozit 2",
        help_text="Introduceti stocul din depozitul 2"
    )
    tax_percent = forms.DecimalField(
        max_digits=5,
        decimal_places=2,
        min_value=0,
        label="Procent taxe",
        help_text="Introduceti procentul de taxe pentru produs"
    )

    class Meta:
        model = Product
        fields = ['name', 'description', 'category', 'suppliers', 'tags', 'price', 'available']

    def clean_price(self):
        price = self.cleaned_data.get('price')
        if price is None or price <= 0:
            raise ValidationError("Pretul trebuie sa fie mai mare decat 0.")
        return price

    def clean(self):
        cleaned_data = super().clean()
        stock1 = cleaned_data.get('stock_depozit1') or 0
        stock2 = cleaned_data.get('stock_depozit2') or 0
        tax = cleaned_data.get('tax_percent') or 0
        price = cleaned_data.get('price')
        available = cleaned_data.get('available', True)

        total_stock = stock1 + stock2
        if total_stock == 0 and available:
            raise ValidationError("Un produs fara stoc nu poate fi setat ca disponibil!")

        if tax > 100:
            raise ValidationError("Procentul de taxe nu poate depasi 100%.")

        cleaned_data['stock'] = total_stock
        cleaned_data['price'] = price + (price * tax / 100)

        return cleaned_data


class CustomUserRegistrationForm(UserCreationForm):
    class Meta:
        model = CustomUser
        fields = [
            "username", "email", "first_name", "last_name", "password1", "password2",
            "phone_number", "address", "city", "birth_date", "gender",
            "newsletter_subscribed"
        ]
        labels = {
            "phone_number": "Numar de telefon",
            "address": "Adresa",
            "city": "Oras",
            "birth_date": "Data nasterii",
            "gender": "Gen",
            "newsletter_subscribed": "Abonare newsletter"
        }
        help_texts = {
            "phone_number": "Introduceti numarul fara spatii sau caractere speciale.",
            "birth_date": "Format: YYYY-MM-DD"
        }

    def clean_phone_number(self):
        phone = self.cleaned_data.get("phone_number")
        if phone:
            if not phone.isdigit():
                raise forms.ValidationError("Numarul de telefon trebuie sa contina doar cifre.")
            if len(phone) != 10:
                raise forms.ValidationError("Numarul de telefon trebuie sa aiba 10 cifre.")
        return phone

    def clean_birth_date(self):
        birth = self.cleaned_data.get("birth_date")
        if birth and birth > date.today():
            raise forms.ValidationError("Data nasterii nu poate fi in viitor.")
        return birth

    def clean_gender(self):
        gender = self.cleaned_data.get("gender")
        if not gender:
            raise forms.ValidationError("Trebuie sa selectati un gen.")
        return gender

    def clean(self):
        cleaned_data = super().clean()
        birth = cleaned_data.get("birth_date")
        newsletter = cleaned_data.get("newsletter_subscribed")

        if not birth:
            raise forms.ValidationError("Trebuie sa introduceti data nasterii pentru a va inregistra.")

        if newsletter and not birth:
            raise forms.ValidationError(
                "Trebuie sa introduceti data nasterii daca doriti sa va abonati la newsletter."
            )
        
    def clean_email(self):
        email = self.cleaned_data.get("email")
        if email and CustomUser.objects.filter(email=email).exists():
            raise ValidationError("Acest email este deja utilizat.")
        return email

       
class CustomLoginForm(forms.Form):
    username = forms.CharField(
        max_length=150,
        label="Username",
        widget=forms.TextInput(attrs={'placeholder': 'Introduceti username-ul'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Introduceti parola'}),
        label="Parola"
    )
    remember_me = forms.BooleanField(
        required=False,
        label="Pastreaza-ma logat timp de o zi"
    )

class PromotionForm(forms.ModelForm):
    expiration_date = forms.DateField(widget=forms.SelectDateWidget)

    class Meta:
        model = Promotion
        fields = ['subject', 'message', 'expiration_date', 'categories']
        widgets = {
            'categories': forms.CheckboxSelectMultiple(),
        }