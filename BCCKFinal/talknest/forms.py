from django import forms
from .models import Topic
from .models import UserProfile
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


class TopicForm(forms.ModelForm):
    class Meta:
        model = Topic
        fields = ['name', 'description', 'banner', 'logo']
        labels = {
            'name': 'Tên topic',
            'description': 'Mô tả topic',
            'banner': 'Ảnh banner',
            'logo': 'Logo topic',
        }
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control'}),
        }


from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({
                "class": "input-field"
            })
class AvatarUploadForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['avatar_url', 'cover_image']  # ✅ phải có cover_image

from django import forms
from .models import Post
from ckeditor.widgets import CKEditorWidget

class PostForm(forms.ModelForm):
    content = forms.CharField(widget=CKEditorWidget(), required=False)

    class Meta:
        model = Post
        fields = ['topic', 'title', 'content', 'media_file', 'link']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Nếu mở form trong cộng đồng → form có initial['community']
        if self.initial.get('topic'):
            self.fields['topic'].widget = forms.HiddenInput()

        # 🔥 LUÔN required (CREATE trong home và CREATE trong community đều cần)
            self.fields['topic'].required =False
            # Không bắt buộc media và link
        self.fields['media_file'].required = False
        self.fields['link'].required = False
