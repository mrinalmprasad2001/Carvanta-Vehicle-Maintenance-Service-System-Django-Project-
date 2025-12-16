from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from .models import User, Feedback, Diagnosis, WorkProgress, Booking


class UserRegisterForm(UserCreationForm):
    """
    Form for user registration.
    Extends UserCreationForm to include first_name, last_name, email, and phone.
    Automatically sets role to USER.
    """
    first_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First Name'})
    )
    last_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last Name'})
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email', 'autocomplete': 'email'})
    )
    phone = forms.CharField(
        max_length=10,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Phone Number', 'maxlength': '10'})
    )

    class Meta:
        model = User
        fields = [
            'username', 'first_name', 'last_name', 'email', 'phone',
            'password1', 'password2'
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Username'})
        self.fields['password1'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Password'})
        self.fields['password2'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Confirm Password'})

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise ValidationError("A user with this email already exists.")
        return email

    def clean_phone(self):
        phone = self.cleaned_data.get('phone')
        if not phone.isdigit() or len(phone) != 10:
            raise ValidationError("Phone number must be exactly 10 digits.")
        return phone

    def save(self, commit=True):
        """
        Save user with USER role and hashed password.
        UserCreationForm's save() method handles password hashing automatically.
        Explicitly saves all personal information fields to ensure persistence.
        """

        user = super().save(commit=False)
        user.role = 'USER'
        user.is_active = True
        user.email = self.cleaned_data.get('email', '')
        user.phone = self.cleaned_data.get('phone', '')
        user.first_name = self.cleaned_data.get('first_name', '')
        user.last_name = self.cleaned_data.get('last_name', '')
        
        if commit:
            user.save()
            self.save_m2m()
        
        return user


class BasicInfoForm(forms.ModelForm):
    """
    Form for updating basic user information (First Name to Phone Number).
    """
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'phone']
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['email'].widget.attrs['readonly'] = True
            self.fields['email'].widget.attrs['class'] = 'form-control bg-light'
        
        self.fields['first_name'].required = False
        self.fields['last_name'].required = False
        self.fields['phone'].required = False
        
        for field in self.fields:
            if field != 'email':
                self.fields[field].widget.attrs.update({'class': 'form-control'})

    def save(self, commit=True):
        """
        Save basic information fields to database.
        """
        instance = super().save(commit=False)
        if self.instance and self.instance.pk:
            instance.email = self.instance.email
        
        for field_name in ['first_name', 'last_name']:
            if field_name in self.cleaned_data:
                setattr(instance, field_name, self.cleaned_data[field_name] or '')
        
        if 'phone' in self.cleaned_data and self.cleaned_data['phone']:
            instance.phone = self.cleaned_data['phone']
        elif not instance.phone and self.instance and self.instance.pk:
            instance.phone = self.instance.phone
        
        if commit:
            instance.save()
        return instance
    
    def clean_phone(self):
        phone = self.cleaned_data.get('phone')
        if phone and (not phone.isdigit() or len(phone) != 10):
            raise ValidationError("Phone number must be exactly 10 digits.")
        return phone


class AddressInfoForm(forms.ModelForm):
    """
    Form for updating address information (Address to Pincode).
    """
    class Meta:
        model = User
        fields = ['address', 'city', 'state', 'pincode']
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        for field in self.fields:
            self.fields[field].widget.attrs.update({'class': 'form-control'})

    def save(self, commit=True):
        """
        Save address fields to database.
        """
        instance = super().save(commit=False)

        for field_name in ['address', 'city', 'state', 'pincode']:
            if field_name in self.cleaned_data:
                value = self.cleaned_data[field_name]
                setattr(instance, field_name, value if value else None)
        
        if commit:
            instance.save()
        return instance

class ProfileUpdateForm(BasicInfoForm):
    """
    Legacy form - kept for backward compatibility.
    Use BasicInfoForm and AddressInfoForm instead.
    """
    pass


class PasswordChangeForm(forms.Form):
    """
    Custom password change form.
    """
    old_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Current Password'}),
        label='Current Password'
    )
    new_password1 = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'New Password'}),
        label='New Password',
        min_length=8
    )
    new_password2 = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm New Password'}),
        label='Confirm New Password'
    )

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

    def clean_old_password(self):
        old_password = self.cleaned_data.get('old_password')
        if not self.user.check_password(old_password):
            raise ValidationError("Your old password was entered incorrectly. Please enter it again.")
        return old_password

    def clean_new_password2(self):
        password1 = self.cleaned_data.get('new_password1')
        password2 = self.cleaned_data.get('new_password2')
        if password1 and password2 and password1 != password2:
            raise ValidationError("The two password fields didn't match.")
        return password2

    def save(self, commit=True):
        password = self.cleaned_data['new_password1']
        self.user.set_password(password)
        if commit:
            self.user.save()
        return self.user


class ServicerRegisterForm(UserCreationForm):
    """
    Form for servicer registration.
    Extends UserCreationForm to include service center name, email, and phone.
    Automatically sets role to SERVICER and creates Servicer model instance.
    """
    service_center_name = forms.CharField(
        max_length=100,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Service Center Name'})
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email', 'autocomplete': 'email'})
    )
    phone = forms.CharField(
        max_length=10,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Phone Number', 'maxlength': '10'})
    )
    location = forms.CharField(
        max_length=100,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Work Location'})
    )
    work_types = forms.CharField(
        max_length=200,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Type of Work (comma-separated)'}),
        help_text='Enter types of work you can do, separated by commas (e.g., Oil Change, Brake Repair, Tire Service)'
    )

    class Meta:
        model = User
        fields = [
            'username', 'service_center_name', 'email', 'phone', 'location', 'work_types',
            'password1', 'password2'
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Username'})
        self.fields['password1'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Password'})
        self.fields['password2'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Confirm Password'})

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise ValidationError("A user with this email already exists.")
        return email

    def clean_phone(self):
        phone = self.cleaned_data.get('phone')
        if not phone.isdigit() or len(phone) != 10:
            raise ValidationError("Phone number must be exactly 10 digits.")
        return phone

    def save(self, commit=True):
        """
        Save servicer with SERVICER role and hashed password.
        Also creates the Servicer model instance linked to the user.
        """
        user = super().save(commit=False)
        user.role = 'SERVICER'
        user.is_active = True
        user.email = self.cleaned_data.get('email', '')
        user.phone = self.cleaned_data.get('phone', '')
        user.first_name = self.cleaned_data.get('service_center_name', '')
        user.location = self.cleaned_data.get('location', '')
        user.work_types = self.cleaned_data.get('work_types', '')
        
        if commit:
            user.save()
            self.save_m2m()
            from .models import Servicer
            location_value = self.cleaned_data.get('location', '')
            work_types_value = self.cleaned_data.get('work_types', '')
            Servicer.objects.create(
                name=self.cleaned_data.get('service_center_name', ''),
                work_type=work_types_value,
                location=location_value,
                phone=self.cleaned_data.get('phone', ''),
                email=user.email,
                available_time='9:00 AM - 6:00 PM',
                status='Available'
            )
        
        return user


class ServicerBasicInfoForm(forms.ModelForm):
    """
    Form for updating basic servicer information (Owner Name to Phone Number).
    """
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'phone', 'available_time']
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['email'].widget.attrs['readonly'] = True
            self.fields['email'].widget.attrs['class'] = 'form-control bg-light'
        
        self.fields['first_name'].required = False
        self.fields['last_name'].required = False
        self.fields['phone'].required = False
        
        for field in self.fields:
            if field != 'email':
                self.fields[field].widget.attrs.update({'class': 'form-control'})

    def save(self, commit=True):
        """
        Save basic servicer information fields to database.
        Also updates the linked Servicer model instance.
        """
        instance = super().save(commit=False)
        if self.instance and self.instance.pk:
            instance.email = self.instance.email
        
        for field_name in ['first_name', 'last_name']:
            if field_name in self.cleaned_data:
                setattr(instance, field_name, self.cleaned_data[field_name] or '')
        
        if 'phone' in self.cleaned_data and self.cleaned_data['phone']:
            instance.phone = self.cleaned_data['phone']
        elif not instance.phone and self.instance and self.instance.pk:
            instance.phone = self.instance.phone
        
        if 'available_time' in self.cleaned_data:
            value = self.cleaned_data['available_time']
            instance.available_time = value if value else '9:00 AM - 6:00 PM'
        elif not instance.available_time:
            instance.available_time = '9:00 AM - 6:00 PM'
        
        if commit:
            instance.save()
            
            try:
                from .models import Servicer
                servicer = Servicer.objects.get(email=instance.email)
                servicer.available_time = instance.available_time or '9:00 AM - 6:00 PM'
                servicer.save()
            except Servicer.DoesNotExist:
                pass
        
        return instance
    
    def clean_phone(self):
        phone = self.cleaned_data.get('phone')
        if phone and (not phone.isdigit() or len(phone) != 10):
            raise ValidationError("Phone number must be exactly 10 digits.")
        return phone


class ServicerAddressInfoForm(forms.ModelForm):
    """
    Form for updating servicer address information (Address to Pincode).
    """
    class Meta:
        model = User
        fields = ['address', 'city', 'state', 'pincode']
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        for field in self.fields:
            self.fields[field].widget.attrs.update({'class': 'form-control'})

    def save(self, commit=True):
        """
        Save address fields to database.
        """
        instance = super().save(commit=False)

        for field_name in ['address', 'city', 'state', 'pincode']:
            if field_name in self.cleaned_data:
                value = self.cleaned_data[field_name]
                setattr(instance, field_name, value if value else None)
        
        if commit:
            instance.save()
        return instance


class ServicerInfoForm(forms.ModelForm):
    """
    Form for updating servicer-specific information (Location and Work Types).
    """
    class Meta:
        model = User
        fields = ['location', 'work_types']
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        self.fields['location'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Work Location'
        })
        self.fields['work_types'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Type of Work (comma-separated)'
        })
        self.fields['work_types'].help_text = 'Enter types of work you can do, separated by commas (e.g., Oil Change, Brake Repair, Tire Service)'

    def save(self, commit=True):
        """
        Save servicer information fields to database.
        Also updates the linked Servicer model instance.
        """
        instance = super().save(commit=False)
        
        if 'location' in self.cleaned_data:
            value = self.cleaned_data['location']
            instance.location = value if value else None
        if 'work_types' in self.cleaned_data:
            value = self.cleaned_data['work_types']
            instance.work_types = value if value else None
        
        if commit:
            instance.save()
            
            try:
                from .models import Servicer
                servicer = Servicer.objects.get(email=instance.email)
                if 'location' in self.cleaned_data:
                    servicer.location = self.cleaned_data['location'] or ''
                if 'work_types' in self.cleaned_data:
                    servicer.work_type = self.cleaned_data['work_types'] or ''
                servicer.save()
            except Servicer.DoesNotExist:
                pass
        
        return instance

class ServicerProfileUpdateForm(ServicerBasicInfoForm):
    """
    Legacy form - kept for backward compatibility.
    Use ServicerBasicInfoForm and ServicerAddressInfoForm instead.
    """
    pass


class FeedbackForm(forms.ModelForm):
    """
    Form for submitting feedback/rating for a completed booking.
    """
    class Meta:
        model = Feedback
        fields = ['rating', 'message']
        widgets = {
            'rating': forms.Select(attrs={'class': 'form-control'}),
            'message': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Your feedback...'})
        }


class AcceptBookingForm(forms.Form):
    """
    Form for accepting a booking request.
    """
    pickup_choice = forms.ChoiceField(
        choices=[("pickup", "Servicer will pickup"), ("user_brings", "User will bring vehicle")],
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Vehicle Delivery Method'
    )


class RejectBookingForm(forms.Form):
    """
    Form for rejecting a booking request with a reason.
    """
    reason = forms.CharField(
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Please provide a reason for rejection...'}),
        label='Rejection Reason',
        required=True
    )


class DiagnosisForm(forms.ModelForm):
    """
    Form for creating a diagnosis for a booking.
    """
    class Meta:
        model = Diagnosis
        fields = ['report', 'work_items', 'estimated_cost', 'estimated_completion_time']
        widgets = {
            'report': forms.Textarea(attrs={'class': 'form-control', 'rows': 5, 'placeholder': 'Diagnosis report...'}),
            'work_items': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Comma-separated list of work items...'}),
            'estimated_cost': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0.00', 'step': '0.01'}),
            'estimated_completion_time': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., 2-3 days'})
        }


class ProgressUpdateForm(forms.ModelForm):
    """
    Form for adding progress updates to ongoing work.
    """
    class Meta:
        model = WorkProgress
        fields = ['title', 'description']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Progress title...'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Progress description...'})
        }


class CompleteWorkForm(forms.Form):
    """
    Form for marking work as completed and requesting payment.
    """
    final_amount = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=True,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0.00', 'step': '0.01'}),
        label='Final Amount (₹)'
    )
    completion_notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Completion notes (optional)...'}),
        label='Completion Notes'
    )
