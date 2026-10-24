from decimal import Decimal


class Cart:
    def __init__(self, request):
        self.session = request.session
        cart = self.session.get('cart', {})
        if not isinstance(cart, dict):
            cart = {}
        self.cart = cart

    def save(self):
        self.session['cart'] = self.cart
        self.session.modified = True

    def add(self, variant_id, quantity=1):
        # variant_id stored as string key
        # quantity is added to existing quantity
        key = str(variant_id)
        if key in self.cart:
            self.cart[key] += quantity
        else:
            self.cart[key] = quantity
        self.save()

    def update(self, variant_id, quantity):
        # Set exact quantity; remove if 0 or less
        key = str(variant_id)
        if quantity <= 0:
            self.remove(variant_id)
        else:
            self.cart[key] = quantity
            self.save()

    def remove(self, variant_id):
        key = str(variant_id)
        if key in self.cart:
            del self.cart[key]
            self.save()

    def clear(self):
        self.cart = {}
        self.save()

    def __iter__(self):
        # Yield dicts with variant, product info, quantity, price, total
        from catalog.models import ProductVariant
        variant_ids = [int(id) for id in self.cart.keys() if str(id).isdigit()]
        variants = ProductVariant.objects.filter(id__in=variant_ids).select_related('product')
        variant_map = {v.id: v for v in variants}

        for key, quantity in list(self.cart.items()):
            try:
                vid = int(key)
            except (ValueError, TypeError):
                continue
            variant = variant_map.get(vid)
            if variant:
                price = variant.price  # uses price_override or base_price
                yield {
                    'variant': variant,
                    'product': variant.product,
                    'quantity': quantity,
                    'price': price,
                    'total': price * quantity,
                    'variant_id': variant.id,
                }

    def __len__(self):
        return sum(self.cart.values())

    def get_subtotal(self):
        return sum((item['total'] for item in self), Decimal('0.00'))

    def get_variant_ids(self):
        return [int(id) for id in self.cart.keys() if str(id).isdigit()]
