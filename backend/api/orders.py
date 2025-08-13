from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional, Dict
import uuid
from datetime import datetime
import sqlite3
import os
import json
from backend.agents import ask_agent  # Import ask_agent for the billing functionality

class CardDetails(BaseModel):
    card_number: str = Field(min_length=16, max_length=16)
    expiry_month: str = Field(min_length=2, max_length=2)
    expiry_year: str = Field(min_length=2, max_length=2)
    cvv: str = Field(min_length=3, max_length=4)

class CartItem(BaseModel):
    sku: str
    quantity: int = Field(..., gt=0)
    selected_color: Optional[str] = None
    selected_size: Optional[str] = None

class CheckoutRequest(BaseModel):
    name: str = Field(..., min_length=2)
    address: str = Field(..., min_length=5)
    phone: str = Field(..., min_length=10)
    payment_method: str = Field(..., pattern='^(CREDIT_CARD|DEBIT_CARD|COD)$')
    city: Optional[str] = Field(None, min_length=2)
    postal_code: Optional[str] = Field(None, min_length=5)
    cart: List[CartItem] = Field(..., min_items=1)
    card_details: Optional[CardDetails] = None

class OrderResponse(BaseModel):
    order_id: str
    status: str
    message: str

# Add the billing checkout request model from agents.py
class BillingCheckoutRequest(BaseModel):
    name: str
    address: str
    phone: str
    payment_method: str
    city: Optional[str] = None
    postal_code: Optional[str] = None
    cart: List[str]

router = APIRouter()

@router.post("/checkout", response_model=OrderResponse)
async def checkout(request: CheckoutRequest):
    try:
        # Log the received request data
        print("Received checkout request:", request.dict())
        
        # Validate payment method and card details
        if request.payment_method in ['CREDIT_CARD', 'DEBIT_CARD']:
            if not request.card_details:
                raise HTTPException(
                    status_code=400,
                    detail="Card details are required for card payments"
                )
                
            # Additional card validation
            current_year = datetime.now().year % 100
            month = int(request.card_details.expiry_month)
            year = int(request.card_details.expiry_year)
            
            if month < 1 or month > 12:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid expiry month"
                )
            
            if year < current_year or (year == current_year and month < datetime.now().month):
                raise HTTPException(
                    status_code=400,
                    detail="Card has expired"
                )
        
        # Generate a unique order ID
        order_id = f"ORD-{uuid.uuid4().hex[:8].upper()}"
        
        # Get DB path
        base_dir = os.path.dirname(os.path.dirname(__file__))
        db_path = os.path.join(base_dir, 'data', 'products.db')
        
        # Connect to database
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        try:
            # Validate cart items and check stock
            if not request.cart:
                raise HTTPException(
                    status_code=400,
                    detail="Cart cannot be empty"
                )

            skus = [item.sku for item in request.cart]
            placeholders = ','.join('?' * len(skus))
            cursor.execute(
                f"SELECT sku, price, name, inStock FROM products WHERE sku IN ({placeholders})",
                skus
            )
            products = cursor.fetchall()
            
            if len(products) != len(skus):
                missing_skus = set(skus) - set(p[0] for p in products)
                raise HTTPException(
                    status_code=400,
                    detail=f"Products not found: {', '.join(missing_skus)}"
                )
            
            # Check if all items are in stock
            out_of_stock = [p[2] for p in products if not p[3]]
            if out_of_stock:
                raise HTTPException(
                    status_code=400,
                    detail=f"Out of stock items: {', '.join(out_of_stock)}"
                )
            
            # Create a map of SKU to price from products
            sku_to_price = {p[0]: p[1] for p in products}
            
            # Calculate total considering quantities
            total = sum(sku_to_price[item.sku] * item.quantity for item in request.cart)
            
            # Convert cart items to dict for JSON serialization
            cart_items_json = json.dumps([{
                'sku': item.sku,
                'quantity': item.quantity,
                'selected_color': item.selected_color,
                'selected_size': item.selected_size
            } for item in request.cart])

            # Save order to database
            cursor.execute('''
                INSERT INTO orders (
                    order_id, name, address, phone, city,
                    postal_code, payment_method, cart_items,
                    total_amount, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                order_id, request.name, request.address,
                request.phone, request.city, request.postal_code,
                request.payment_method, cart_items_json,
                total, 'PENDING', datetime.utcnow()
            ))
            
            # Process payment
            if request.payment_method in ['CREDIT_CARD', 'DEBIT_CARD']:
                # Store card details securely (in a real app, you would only store a token)
                card_details = request.card_details.dict() if request.card_details else None
                
                # Mask card number for security
                if card_details:
                    card_details['card_number'] = '*' * 12 + card_details['card_number'][-4:]
                    
                # In a real application, you would integrate with a payment gateway here
                # cursor.execute(
                #     "UPDATE orders SET status = 'PAID', card_details = ? WHERE order_id = ?",
                #     (json.dumps(card_details) if card_details else None, order_id)
                # )
                payment_status = "Payment processed successfully"
            else:
                payment_status = "Cash on delivery"
            
            conn.commit()
            
            return OrderResponse(
                order_id=order_id,
                status="success",
                message=f"Order placed successfully. {payment_status}. Your order ID is {order_id}"
            )
            
        finally:
            conn.close()
            
    except sqlite3.Error as e:
        raise HTTPException(
            status_code=500,
            detail=f"Database error: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e))

# Add billing checkout endpoint for compatibility with agents.py
@router.post("/billing-checkout")
async def billing_checkout(request: BillingCheckoutRequest):
    """
    Billing checkout endpoint that uses the agents billing functionality.
    This is the endpoint that was previously at /api/agents/checkout
    """
    try:
        # Create state for the billing node
        state = {
            'checkout_data': request.dict(), 
            'query': f"Process checkout for {request.name}"
        }
        
        # Import the compiled graph from agents
        from backend.agents import compiled_graph
        result = compiled_graph.invoke(state)
        
        if 'error' in result:
            raise HTTPException(status_code=400, detail=result['error'])
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
