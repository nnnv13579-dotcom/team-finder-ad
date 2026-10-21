from django import forms
from django.contrib.auth import authenticate, get_user_model, password_validation

from core.validators import validate_github_url
from projects.constants import EMAIL_MAX_LENGTH, PHONE_DIGITS
from .constants import NAME_MAX_LENGTH
from .validators import normalize_phone

User = get_user_model()


class SkillInputForm(forms.Form):
    skill_id = forms.IntegerField(min_value=1, required=False)
    name = forms.CharField(max_length=NAME_MAX_LENGTH, required=False)

    def clean_name(self):
        if "name" in self.data and not isinstance(self.data["name"], str):
            raise forms.ValidationError("Название навыка должно быть строкой.")
        return self.cleaned_data["name"]

    def clean(self):
        data = super().clean()
        if ("skill_id" in self.data) == ("name" in self.data):
            raise forms.ValidationError("Передайте skill_id или name.")
        field = "skill_id" if "skill_id" in self.data else "name"
        if field in data and not data[field]:
            self.add_error(field, "Это поле обязательно.")
        return data


class RegistrationForm(forms.Form):
    name = forms.CharField(label="Имя", max_length=NAME_MAX_LENGTH)
    surname = forms.CharField(label="Фамилия", max_length=NAME_MAX_LENGTH)
    email = forms.EmailField(label="Электронная почта", max_length=EMAIL_MAX_LENGTH)
    password = forms.CharField(
        label="Пароль", strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )
    password_confirm = forms.CharField(
        label="Подтверждение пароля", strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    def clean_email(self):
        email = User.objects.normalize_email(self.cleaned_data["email"])
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Пользователь с таким email уже существует.")
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirmation = cleaned_data.get("password_confirm")
        if password and confirmation and password != confirmation:
            self.add_error("password_confirm", "Пароли не совпадают.")
        if password:
            user = User(**{
                field: cleaned_data.get(field, "")
                for field in ("name", "surname", "email")
            })
            try:
                password_validation.validate_password(password, user)
            except forms.ValidationError as error:
                self.add_error("password", error)
        return cleaned_data

    def save(self):
        return User.objects.create_user(
            email=self.cleaned_data["email"],
            password=self.cleaned_data["password"],
            name=self.cleaned_data["name"],
            surname=self.cleaned_data["surname"],
        )


class EmailAuthenticationForm(forms.Form):
    email = forms.EmailField(label="Электронная почта", max_length=EMAIL_MAX_LENGTH)
    password = forms.CharField(
        label="Пароль", strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )

    def __init__(self, request=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.request = request
        self.user_cache = None

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get("email")
        password = cleaned_data.get("password")
        if email and password:
            self.user_cache = authenticate(
                self.request, email=email, password=password
            )
            if self.user_cache is None:
                raise forms.ValidationError("Неверный email или пароль")
        return cleaned_data

    def get_user(self):
        return self.user_cache


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["name", "surname", "avatar", "phone", "github_url", "about"]

    def clean_phone(self):
        phone = normalize_phone(self.cleaned_data["phone"])
        national_number = phone[-PHONE_DIGITS:]
        aliases = [f"8{national_number}", f"+7{national_number}"]
        if User.objects.exclude(pk=self.instance.pk).filter(phone__in=aliases).exists():
            raise forms.ValidationError("Этот телефон уже используется другим пользователем.")
        return f"+7{national_number}"

    def clean_github_url(self):
        url = self.cleaned_data["github_url"]
        return validate_github_url(url)
