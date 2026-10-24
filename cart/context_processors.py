def cart_context(request):
    from cart.cart import Cart
    return {'cart': Cart(request)}
