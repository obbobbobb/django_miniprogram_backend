from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework.decorators import api_view, permission_classes
from django.contrib.auth import get_user_model
from django.core.cache import cache
import requests
from .models import User, Address
from .serializers import UserSerializer, RegisterSerializer, MyTokenObtainPairSerializer, AddressSerializer

User = get_user_model()


class UserListView(generics.ListAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAdminUser]


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class MyTokenObtainPairView(TokenObtainPairView):
    serializer_class = MyTokenObtainPairSerializer

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code == 200:
            user = User.objects.get(username=request.data['username'])
            user.is_online = True
            user.save()
        return response


class LogoutView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        request.user.is_online = False
        request.user.save()
        return Response(status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def wx_login(request):
    """
    微信小程序登录接口
    流程：接收小程序code -> 调用微信接口 -> 获取openid -> 创建/更新用户 -> 返回token
    """
    code = request.data.get('code')
    if not code:
        return Response(
            {'error': '缺少code参数'},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        # 微信登录凭证校验接口配置
        appid = "wxcd982df5e667e3d2"  # 请替换为实际的小程序appid
        secret = "fbc03956afb50db3aabf6766e9317223"  # 请替换为实际的小程序secret

        # 调用微信接口获取openid和session_key
        wx_url = f"https://api.weixin.qq.com/sns/jscode2session"
        params = {
            'appid': appid,
            'secret': secret,
            'js_code': code,
            'grant_type': 'authorization_code'
        }

        wx_response = requests.get(wx_url, params=params)
        wx_data = wx_response.json()

        if 'errcode' in wx_data:
            return Response(
                {'error': f'微信接口错误: {wx_data.get("errmsg", "未知错误")}'},
                status=status.HTTP_400_BAD_REQUEST
            )

        openid = wx_data.get('openid')
        session_key = wx_data.get('session_key')

        if not openid:
            return Response(
                {'error': '无法获取openid'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # 查找或创建用户
        user, created = User.objects.get_or_create(
            username=openid,
            defaults={
                'first_name': '微信用户',
                'email': f'{openid}@wechat.temp'
            }
        )

        # 更新用户信息
        if hasattr(user, 'profile'):
            user.profile.wx_openid = openid
            user.profile.wx_session_key = session_key
            user.profile.save()

        # 生成JWT token
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(user)

        # 缓存session_key（可选）
        cache.set(f'wx_session_{user.id}', session_key, timeout=7200)

        return Response({
            'token': str(refresh.access_token),
            'refresh': str(refresh),
            'openid': openid,
            'session_key': session_key,
            'user': {
                'id': user.id,
                'username': user.username,
                'nickname': user.profile.nickname if hasattr(user, 'profile') else '微信用户',
                'avatar': user.profile.avatar.url if hasattr(user, 'profile') and user.profile.avatar else None
            }
        })

    except Exception as e:
        return Response(
            {'error': f'登录失败: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def check_token(request):
    """检查token有效性"""
    return Response({'valid': True, 'user': {
        'id': request.user.id,
        'username': request.user.username,
        'nickname': request.user.profile.nickname if hasattr(request.user, 'profile') else request.user.username
    }})


@api_view(['PUT'])
@permission_classes([permissions.IsAuthenticated])
def update_profile(request):
    """更新用户资料"""
    user = request.user

    # 更新基本信息
    if hasattr(user, 'profile'):
        profile = user.profile
        nickname = request.data.get('nickname')
        if nickname:
            profile.nickname = nickname

        avatar = request.data.get('avatar')
        if avatar:
            profile.avatar = avatar

        profile.save()

    return Response({
        'message': '资料更新成功',
        'user': {
            'id': user.id,
            'username': user.username,
            'nickname': user.profile.nickname if hasattr(user, 'profile') else user.username,
            'avatar': user.profile.avatar.url if hasattr(user, 'profile') and user.profile.avatar else None
        }
    })


class AddressListCreateView(generics.ListCreateAPIView):
    serializer_class = AddressSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class AddressDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = AddressSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)

    def perform_update(self, serializer):
        serializer.save(user=self.request.user)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def set_default_address(request, pk):
    """设置默认地址"""
    try:
        address = Address.objects.get(pk=pk, user=request.user)
        # 取消其他默认地址
        Address.objects.filter(user=request.user, is_default=True).update(is_default=False)
        # 设置当前地址为默认
        address.is_default = True
        address.save()
        return Response({'message': '已设为默认地址'})
    except Address.DoesNotExist:
        return Response({'error': '地址不存在'}, status=status.HTTP_404_NOT_FOUND)
