from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    watchlist=models.ManyToManyField("Listing",blank=True,related_name="watchlists")
    PERSONAL_COLORS= [
        ('#FC7E2A', 'Orange'),
        ('#41C2D8', 'Summer Sky'),
        ('#E7E14A', 'Manz Yellow'),
        ('#FCB8B7', 'Peach Pink'),
        ('#FEE50E', 'Banana'),
        ('#279732', 'Forest Green'),
        ('#CD1B65','Ruby Pink'),
        ('#B44392','Purple'),
        ('#5D79BA','Havelock Blue')
    ] 
    personal_color = models.CharField(
    max_length=20,
    choices=PERSONAL_COLORS,
    default='#454444',   
    )



class Listing(models.Model):
    #(value in the data base, the text user sees)
    CATEGORY_CHOICES = [
        ('None', 'None'),
        ('Fashion', 'Fashion'),
        ('Home', 'Home'),
        ('Toys', 'Toys'),
        ('Electronics', 'Electronics'),
        ('Pets', 'Pets'),
    ]

    creator_user= models.ForeignKey(User, on_delete=models.CASCADE ,related_name="listings")
    title= models.CharField()
    start_price = models.DecimalField(max_digits=10, decimal_places=2)
    current_price = models.DecimalField(max_digits=10, decimal_places=2)
    description= models.CharField(max_length=300)
    image_url= models.URLField(max_length=200,null=True, blank=True, default=None)
    
    category = models.CharField(
        max_length=50,
        choices=CATEGORY_CHOICES,
        default='None',
        blank=True,
        null=True
    )

    active= models.BooleanField(default=True)
    first_bidding_done= models.BooleanField(default=False)
    winner=models.ForeignKey(User,on_delete=models.SET_NULL, null=True , related_name="won_auctions")

    


class Bid(models.Model):
    listing= models.ForeignKey(Listing, on_delete=models.CASCADE,related_name="bids")
    bid_price = models.DecimalField(max_digits=10, decimal_places=2)
    bidder= models.ForeignKey(User, on_delete=models.CASCADE,related_name="bidders")

class Comments(models.Model):
    listing= models.ForeignKey(Listing, on_delete=models.CASCADE,related_name="comments")
    comment=models.CharField(max_length=300)
    creator= models.ForeignKey(User, on_delete=models.CASCADE,related_name="commenter")


