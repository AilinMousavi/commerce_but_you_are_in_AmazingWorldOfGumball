from django.contrib.auth import authenticate, login, logout 
from django.db import IntegrityError
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse

from .models import User , Listing , Bid , Comments
from django.contrib.auth.decorators import login_required

def index(request):
    active_listings=[]
    for listing in Listing.objects.all():
        if listing.active:
            active_listings.append(listing)
    return render(request, "auctions/index.html",{
        "active_listings":active_listings,
    })


def login_view(request):
    if request.method == "POST":

        # Attempt to sign user in
        username = request.POST["username"]
        password = request.POST["password"]
        user = authenticate(request, username=username, password=password)

        # Check if authentication successful
        if user is not None:
            login(request, user)
            return HttpResponseRedirect(reverse("index"))
        else:
            return render(request, "auctions/login.html", {
                "message": "Invalid username and/or password."
            })
    else:
        return render(request, "auctions/login.html")


def logout_view(request):
    logout(request)
    return HttpResponseRedirect(reverse("index"))


def register(request):
    if request.method == "POST":
        username = request.POST["username"]
        email = request.POST["email"]
        personal_color=request.POST.get("personal_color")

        # Ensure password matches confirmation
        password = request.POST["password"]
        confirmation = request.POST["confirmation"]
        if password != confirmation:
            return render(request, "auctions/register.html", {
                "message": "Passwords must match."
            })

        # Attempt to create new user
        try:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                personal_color=personal_color
            )
            user.save()
        except IntegrityError:
            return render(request, "auctions/register.html", {
                "message": "Username already taken."
            })
        login(request, user)
        return HttpResponseRedirect(reverse("index"))
    else:
        colors=User.PERSONAL_COLORS
        return render(request, "auctions/register.html" ,{
            "colors":colors
        })


@login_required
def create_listing(request):
    if request.method=="POST":
        creator_user=request.user
        title=request.POST.get("title")
        start_price=request.POST.get("start_price")
        current_price=start_price
        description=request.POST.get("description")
        image_url=request.POST.get("image_url")
        category=request.POST.get("category")

        listing=Listing(
            creator_user=creator_user,
            title=title,
            start_price=start_price,
            current_price=current_price,
            description=description,
            image_url=image_url,
            category=category
        )
        listing.save()
        return HttpResponseRedirect(reverse("index"))

    else:
        categoies=Listing.CATEGORY_CHOICES
        return render(request, "auctions/create_listing.html",{
            "categories":categoies
        })




def show_listing(request,id):
    bidder=None
    
    valid_bid_amount=0

    try:
        listing=Listing.objects.get(pk=id)
        
        category= (listing.category!="None")
        number_of_bids = listing.bids.count()

        is_user_creator=(listing.creator_user==request.user)
        if request.user.is_authenticated:
            is_watchlist = request.user.watchlist.filter(pk=listing.id).exists()
        else:
            is_watchlist = False
        


        if request.method=="POST":
            form_name=request.POST.get("form_name")

            if form_name=="watchlist":
                is_watchlist=request.user.watchlist.filter(pk=listing.id).exists()
                watchlist_action=request.POST.get("watchlist_action")
                if watchlist_action=="add":
                    request.user.watchlist.add(listing)
                    
                    
                    
                elif watchlist_action=="remove":
                    request.user.watchlist.remove(listing)
                
                is_watchlist=request.user.watchlist.filter(pk=listing.id).exists()
                return render(request, "auctions/listing.html",{
                        "listing":listing,
                        "is_watchlist":is_watchlist
                        })


            if form_name=="close_action" and is_user_creator:
                listing.active=False
                
                # i tried all solutaion i came up with but they were not working the way they should
                # and i searched about Order By mentioned in the lecture to see if it can help me
                # so i order the highest bid prices first and then 
                # if i have more than one result i order them by the lowest ids to get the bid that was made sooner
                highest_bidder=Bid.objects.filter(listing=listing).order_by('-bid_price','id').first()
                
                if highest_bidder:
                    listing.winner=highest_bidder.bidder
                
                listing.save()





            if form_name=="comment":
                comment_text=request.POST.get("comment")
                creator=request.user

                new_comment=Comments(listing=listing,creator=creator,comment=comment_text)
                new_comment.save()
            
            elif form_name=="bid":
                bid_price=int(request.POST.get("bid"))
               
                '''
                if listing.first_bidding_done!=True and bid_price<listing.start_price:   
                    return render(request, "auctions/listing.html",{
                        "messages":"Your bid must be at least as large as the starting bid",
                        "listing":listing,
                        "listing_comments":listing.comments.all(),
                        "valid_bid_amount":valid_bid_amount,
                        "is_user_current_bidder": (current_bidder_name==request.user.username),
                        "number_of_bids":number_of_bids,
                        "is_watchlist":is_watchlist
                        })

                elif bid_price<=listing.current_price:
                    return render(request, "auctions/listing.html",{
                        "messages":"Your bid must be greater than the current bid",
                        "listing":listing,
                        "listing_comments":listing.comments.all(),
                        "valid_bid_amount":valid_bid_amount,
                        "is_user_current_bidder": (current_bidder_name==request.user.username),
                        "number_of_bids":listing.bids.count(),

                        })
                '''
                bidder=request.user


                list_of_biddings=listing.bids.all()
                number_of_bids = listing.bids.count()

                if not list_of_biddings.exists() or number_of_bids!=0:
                    listing.first_bidding_done=True
                    listing.save()
                    
                listing.current_price=bid_price
                listing.save()

                new_bid=Bid(bid_price=bid_price,bidder=bidder,listing=listing)
                new_bid.save()
                
                listing.refresh_from_db()

                
        
            current_bidder=Bid.objects.filter(listing=listing).order_by('-bid_price','id').first()
            current_bidder_name=None
            if current_bidder:
                current_bidder_name=current_bidder.bidder.username
            

            if listing.start_price==listing.current_price and not listing.first_bidding_done:
                valid_bid_amount=listing.start_price
            else:
                valid_bid_amount=listing.current_price+1

            

            return render(request,"auctions/listing.html",{
            "listing":listing,
            "listing_comments":listing.comments.all(),
            "is_user_current_bidder": (current_bidder_name==request.user.username),
            "valid_bid_amount":valid_bid_amount,
            "number_of_bids":listing.bids.count(),
            "is_watchlist":is_watchlist,
            "category":category,
            
        })

        

        
        elif request.method!="POST":
            

            number_of_bids=listing.bids.count()

            current_bidder=Bid.objects.filter(listing=listing).order_by('-bid_price','id').first()
            current_bidder_name=None
            if current_bidder:
                current_bidder_name=current_bidder.bidder.username

            if listing.current_price==listing.start_price and listing.first_bidding_done==False:
                valid_bid_amount=listing.start_price
            else:
                valid_bid_amount=listing.current_price +1

            return render(request, "auctions/listing.html",{
            "listing":listing,
            "listing_comments":listing.comments.all(),
            "valid_bid_amount":valid_bid_amount,
            "is_user_current_bidder": (current_bidder_name==request.user.username),
            "number_of_bids":number_of_bids,
            "is_watchlist":is_watchlist,
            "category":category,
            "is_user_creator":is_user_creator,
        })


    except Listing.DoesNotExist:
        return render(request,"auctions/not_found.html")



def watchlist(request):

    return render(request,"auctions/watchlist.html",{
        "watchlists":request.user.watchlist.all()
    })

def categories(request):
    categories=Listing.CATEGORY_CHOICES
    return render(request,"auctions/categories.html",{
        "categories":categories
    })

def show_category_listings(request,title):
    categories_list=[]
    for category in Listing.CATEGORY_CHOICES:
        categories_list.append(category[0])

    if title in categories_list:
        category_listings = Listing.objects.filter(category=title).all()
        return render(request,"auctions/show_category_listings.html",{
            "category_listings":category_listings,
            "title":title,
        })

    else:
        return render(request,"auctions/not_found.html")