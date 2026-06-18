"""
Cart Service — manages session-based shopping cart.
Cart data stored in request.session["cart"] as a list of dicts.
"""

from starlette.requests import Request
from typing import List, Dict, Optional


class CartService:
    """Utility class for cart operations on the Starlette session."""

    @staticmethod
    def get_cart(request: Request) -> List[Dict]:
        """Return the current cart items list."""
        return request.session.get("cart", [])

    @staticmethod
    def add_item(request: Request, variant_id: str, quantity: int = 1) -> List[Dict]:
        """Add an item or increment its quantity."""
        cart = request.session.get("cart", [])
        
        # Check if variant already in cart
        for item in cart:
            if item["variant_id"] == variant_id:
                item["quantity"] += quantity
                request.session["cart"] = cart
                return cart
        
        # New item
        cart.append({"variant_id": variant_id, "quantity": quantity})
        request.session["cart"] = cart
        return cart

    @staticmethod
    def update_item(request: Request, variant_id: str, quantity: int) -> List[Dict]:
        """Set the quantity for a specific item. Removes if quantity <= 0."""
        cart = request.session.get("cart", [])
        if quantity <= 0:
            cart = [i for i in cart if i["variant_id"] != variant_id]
        else:
            for item in cart:
                if item["variant_id"] == variant_id:
                    item["quantity"] = quantity
                    break
        request.session["cart"] = cart
        return cart

    @staticmethod
    def remove_item(request: Request, variant_id: str) -> List[Dict]:
        """Remove an item entirely from the cart."""
        cart = request.session.get("cart", [])
        cart = [i for i in cart if i["variant_id"] != variant_id]
        request.session["cart"] = cart
        return cart

    @staticmethod
    def clear_cart(request: Request):
        """Empty the cart."""
        request.session["cart"] = []

    @staticmethod
    def get_cart_count(request: Request) -> int:
        """Total number of items in the cart (sum of quantities)."""
        cart = request.session.get("cart", [])
        return sum(i.get("quantity", 0) for i in cart)
