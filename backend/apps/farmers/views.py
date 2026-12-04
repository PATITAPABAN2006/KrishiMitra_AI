from rest_framework import generics, permissions
from apps.accounts.permissions import IsFarmerRole
from .models import FarmerProfile
from .serializers import FarmerProfileSerializer


class FarmerProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = FarmerProfileSerializer
    permission_classes = [permissions.IsAuthenticated,IsFarmerRole]

    def get_object(self):
        profile, _ = FarmerProfile.objects.get_or_create(user=self.request.user)
        return profile

# Create your views here.
