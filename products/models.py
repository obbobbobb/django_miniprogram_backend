from django.db import models
from django.utils import timezone


class Category(models.Model):
    name = models.CharField(max_length=100, verbose_name='类别名')
    icon = models.ImageField(upload_to='category_icons/', blank=True, null=True, verbose_name='图标')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')

    class Meta:
        verbose_name_plural = '商品类型'

    def __str__(self):
        return self.name


class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='products', verbose_name='类别')
    name = models.CharField(max_length=100, verbose_name='商品名')
    description = models.TextField(blank=True, verbose_name='商品描述')
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='价格')
    image = models.ImageField(upload_to='product_images/', verbose_name='商品图片')
    stock = models.PositiveIntegerField(default=0, verbose_name='商品数量')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='上传')

    class Meta:
        verbose_name_plural = '全部商品'

    def __str__(self):
        return self.name


class Banner(models.Model):
    title = models.CharField(max_length=100, verbose_name='标题')
    image = models.ImageField(upload_to='banners/', verbose_name='轮播图')
    link = models.URLField(blank=True, verbose_name='跳转链接')
    is_active = models.BooleanField(default=True, verbose_name='是否激活')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = '轮播图'

    def __str__(self):
        return self.title
