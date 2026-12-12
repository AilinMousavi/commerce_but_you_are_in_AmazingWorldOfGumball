from django.contrib.auth import authenticate, login, logout 
from django.db import IntegrityError
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse

from decimal import Decimal, InvalidOperation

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
def won_listings(request):
    return render(request, "auctions/won_listings.html", {
        "won_listings": request.user.won_auctions.all()
    })







@login_required
def create_listing(request):
    if request.method=="POST":
        creator_user=request.user
        title=request.POST.get("title")
        start_price=Decimal(request.POST.get("start_price"))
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





def show_listing(request, id):
    bidder = None
    messages = None
    valid_bid_amount = 0

    try:
        listing = Listing.objects.get(pk=id)

        category = (listing.category != "None")
        is_user_creator = (listing.creator_user == request.user)

        if request.user.is_authenticated:
            is_watchlist = request.user.watchlist.filter(pk=listing.id).exists()
        else:
            is_watchlist = False

        if request.method == "POST":
            form_name = request.POST.get("form_name")

            if form_name == "watchlist":
                if not request.user.is_authenticated:
                    return HttpResponseRedirect(reverse("login"))

                watchlist_action = request.POST.get("watchlist_action")

                if watchlist_action == "add":
                    request.user.watchlist.add(listing)

                elif watchlist_action == "remove":
                    request.user.watchlist.remove(listing)

                is_watchlist = request.user.watchlist.filter(pk=listing.id).exists()

            elif form_name == "close_action" and is_user_creator:
                if listing.active:
                    listing.active = False

                    highest_bidder = Bid.objects.filter(
                        listing=listing
                    ).order_by('-bid_price', 'id').first()

                    if highest_bidder:
                        listing.winner = highest_bidder.bidder

                    listing.save()

            elif form_name == "comment":
                if request.user.is_authenticated:
                    comment_text = request.POST.get("comment", "").strip()

                    if comment_text:
                        new_comment = Comments(
                            listing=listing,
                            creator=request.user,
                            comment=comment_text
                        )
                        new_comment.save()
                    else:
                        messages = "Please enter a comment."
                else:
                    messages = "You must log in to comment."

            elif form_name == "bid":

                if not request.user.is_authenticated:
                    messages = "You must log in to place a bid."

                elif not listing.active:
                    messages = "This listing is already closed."

                elif request.user == listing.creator_user:
                    messages = "You cannot bid on your own listing."

                else:
                    bid_input = request.POST.get("bid", "").strip()

                    try:
                        bid_price = Decimal(bid_input)

                        if not bid_price.is_finite() or bid_price < 0:
                            messages = "Please enter a valid bid amount."

                        elif bid_price != bid_price.quantize(Decimal("0.01")):
                            messages = "Please enter an amount with at most two decimal places."

                        else:
                            if listing.bids.exists():
                                minimum_bid = listing.current_price + Decimal("0.01")
                            else:
                                minimum_bid = listing.start_price

                            if bid_price < minimum_bid:
                                messages = f"Your bid must be at least {minimum_bid}."

                            else:
                                bidder = request.user

                                new_bid = Bid(
                                    bid_price=bid_price,
                                    bidder=bidder,
                                    listing=listing
                                )
                                new_bid.save()

                                listing.current_price = bid_price
                                listing.first_bidding_done = True
                                listing.save()

                    except (ValueError, InvalidOperation):
                        messages = "Please enter a valid bid amount."

        # Get the current highest bidder.
        current_bidder = Bid.objects.filter(
            listing=listing
        ).order_by('-bid_price', 'id').first()

        current_bidder_name = None

        if current_bidder:
            current_bidder_name = current_bidder.bidder.username

        # Calculate the minimum amount for the next bid.
        if not listing.bids.exists():
            valid_bid_amount = listing.start_price
        else:
            valid_bid_amount = listing.current_price + Decimal("0.01")

        return render(request, "auctions/listing.html", {
            "listing": listing,
            "listing_comments": listing.comments.all(),
            "is_user_current_bidder": (
                current_bidder_name == request.user.username
                if request.user.is_authenticated else False
            ),
            "valid_bid_amount": valid_bid_amount,
            "number_of_bids": listing.bids.count(),
            "is_watchlist": is_watchlist,
            "category": category,
            "messages": messages,
            "is_user_creator": is_user_creator,
        })

    except Listing.DoesNotExist:
        return render(request, "auctions/not_found.html")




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