from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request

# Mock Exchange Rates (Base: SAR)
MOCK_EXCHANGE_RATES = {
    'SAR': {'rate': 1.0, 'symbol': 'ر.س'},
    'USD': {'rate': 0.27, 'symbol': '$'},
    'EUR': {'rate': 0.25, 'symbol': '€'},
    'AED': {'rate': 0.98, 'symbol': 'د.إ'},
    'GBP': {'rate': 0.21, 'symbol': '£'}
}

class CurrencyMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # 1. Check template cookie
        selected_currency = request.cookies.get("selected_currency", "SAR")
        
        # 2. Validate against available currencies, fallback to SAR
        if selected_currency not in MOCK_EXCHANGE_RATES:
            selected_currency = "SAR"
            
        currency_data = MOCK_EXCHANGE_RATES[selected_currency]
        
        # 3. Inject into request state
        request.state.currency = {
            "code": selected_currency,
            "rate": currency_data["rate"],
            "symbol": currency_data["symbol"]
        }
        
        response = await call_next(request)
        return response

from jinja2 import pass_context

@pass_context
def convert_price(context: dict, price: float) -> str:
    """
    Jinja2 Context Filter to apply exchange rate and format output.
    Uses contextfilter to access request.state.
    """
    if price is None:
        return ""
        
    request = context.get('request')
    if not request or not hasattr(request.state, 'currency'):
        # Fallback if no request context
        return f"{price:,.2f} ر.س"
        
    currency = request.state.currency
    
    try:
        converted_value = float(price) * currency['rate']
        return f"{converted_value:,.2f} {currency['symbol']}"
    except (ValueError, TypeError):
        return f"{price} {currency['symbol']}"
