def shipping_fee(weight_kg, express=False):
    if weight_kg <= 0:
        raise ValueError("weight must be positive")
    if weight_kg <= 1:
        fee = 500
    elif weight_kg <= 5:
        fee = 900
    else:
        fee = 900 + 200 * (weight_kg - 5)
    if express:
        fee += 1500
    return fee
