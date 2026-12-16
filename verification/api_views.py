from rest_framework import generics
from rest_framework.permissions import AllowAny
from .models import Verification
from .serializers import VerificationSerializer

class PublicVerificationAPI(generics.RetrieveAPIView):
    queryset = Verification.objects.all()
    serializer_class = VerificationSerializer
    permission_classes = [AllowAny]
    lookup_field = 'verification_id'
