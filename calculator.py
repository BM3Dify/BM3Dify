def calculate_cost(grams, filament_price, wastage_percent, hours, watts,
                   electricity_rate, printer_price, lifetime_hours, labour,
                   packaging, other, payment_fee_percent, target_margin_percent):
    material = grams * filament_price / 1000
    wastage = material * wastage_percent / 100
    electricity = watts / 1000 * hours * electricity_rate
    depreciation = printer_price / lifetime_hours * hours
    production = material + wastage + electricity + depreciation + labour + packaging + other
    pct = (payment_fee_percent + target_margin_percent) / 100
    selling = production / (1 - pct) if pct < 1 else 0
    payment_fee = selling * payment_fee_percent / 100
    profit = selling - production - payment_fee
    return {
        "production_cost": production,
        "selling_price": selling,
        "profit": profit,
        "breakdown": {
            "Filament": material,
            "Material wastage": wastage,
            "Electricity": electricity,
            "Printer depreciation": depreciation,
            "Labour": labour,
            "Packaging": packaging,
            "Other": other,
            "Payment/platform fee": payment_fee
        }
    }
