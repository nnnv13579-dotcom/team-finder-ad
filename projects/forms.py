from urllib.parse import urlsplit

from django import forms

from .models import Project


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ["name", "description", "github_url", "status"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["status"].choices = [("open", "Открыт"), ("closed", "Закрыт")]

    def clean_github_url(self):
        url = self.cleaned_data["github_url"]
        if url:
            parsed = urlsplit(url)
            if parsed.scheme not in ("http", "https") or parsed.hostname != "github.com":
                raise forms.ValidationError("Укажите ссылку на github.com.")
        return url
