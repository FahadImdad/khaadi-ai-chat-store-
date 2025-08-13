import React, { useState } from 'react';
import { useCart } from '../../contexts/CartContext';
import { useNavigate } from 'react-router-dom';
import { ShoppingBag, ArrowLeft, X } from 'lucide-react';

interface CardDetails {
  card_number: string;
  expiry_month: string;
  expiry_year: string;
  cvv: string;
}

interface CheckoutFormData {
  name: string;
  address: string;
  phone: string;
  payment_method: string;
  city?: string;
  postal_code?: string;
  card_details?: CardDetails;
}

interface OrderResponse {
  order_id: string;
  status: string;
  message: string;
}

const PAYMENT_METHODS = [
  { id: 'COD', label: 'Cash on Delivery', description: 'Pay when you receive your order' },
  { id: 'CREDIT_CARD', label: 'Credit Card', description: 'Secure online payment' },
  { id: 'DEBIT_CARD', label: 'Debit Card', description: 'Secure online payment' },
];

export const CheckoutForm: React.FC = () => {
  const { cart, clearCart } = useCart();
  const navigate = useNavigate();
  const [formData, setFormData] = useState<CheckoutFormData>({
    name: '',
    address: '',
    phone: '',
    payment_method: 'COD',
    city: '',
    postal_code: '',
    card_details: {
      card_number: '',
      expiry_month: '',
      expiry_year: '',
      cvv: ''
    }
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  
  const validateForm = () => {
    if (formData.name.length < 2) return "Name must be at least 2 characters";
    if (formData.address.length < 5) return "Please enter a valid address";
    if (formData.phone.length < 10) return "Please enter a valid phone number";
    if (formData.city && formData.city.length < 2) return "Please enter a valid city";
    if (formData.postal_code && formData.postal_code.length < 5) return "Please enter a valid postal code";
    
    if (formData.payment_method !== 'COD') {
      const { card_details } = formData;
      if (!card_details) return "Card details are required";
      if (card_details.card_number.replace(/\D/g, '').length !== 16) return "Please enter a valid 16-digit card number";
      if (card_details.expiry_month.length !== 2 || parseInt(card_details.expiry_month) < 1 || parseInt(card_details.expiry_month) > 12) {
        return "Please enter a valid expiry month (01-12)";
      }
      if (card_details.expiry_year.length !== 2) return "Please enter a valid expiry year (YY)";
      const currentYear = new Date().getFullYear() % 100;
      const expiryMonth = parseInt(card_details.expiry_month);
      const expiryYear = parseInt(card_details.expiry_year);
      if (expiryYear < currentYear || (expiryYear === currentYear && expiryMonth < new Date().getMonth() + 1)) {
        return "Card has expired";
      }
      if (card_details.cvv.length < 3 || card_details.cvv.length > 4) return "Please enter a valid CVV (3-4 digits)";
    }
    return null;
  };

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) => {
    const { name, value } = e.target;
    
    // Handle nested card_details fields
    if (name.startsWith('card_details.')) {
      const field = name.split('.')[1];
      let processedValue = value;
      
      // Process card number: remove spaces and non-digits
      if (field === 'card_number') {
        processedValue = value.replace(/\D/g, '').slice(0, 16);
      }
      // Process expiry month and year: only digits, max 2 characters
      else if (field === 'expiry_month' || field === 'expiry_year') {
        processedValue = value.replace(/\D/g, '').slice(0, 2);
      }
      // Process CVV: only digits, max 4 characters
      else if (field === 'cvv') {
        processedValue = value.replace(/\D/g, '').slice(0, 4);
      }

      setFormData(prev => ({
        ...prev,
        card_details: {
          ...prev.card_details!,
          [field]: processedValue
        }
      }));
    } else {
      setFormData(prev => ({
        ...prev,
        [name]: value,
        // Clear card details if switching to COD
        card_details: name === 'payment_method' && value === 'COD' ? undefined : prev.card_details
      }));
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      // Transform cart items to match backend format
      const cartItems = cart.map(item => ({
        sku: item.product.sku,
        quantity: item.quantity,
        selected_color: item.selectedColor,
        selected_size: item.selectedSize
      })).filter(item => item.sku); // Filter out any items without SKUs
      
      const checkoutData = {
        name: formData.name,
        address: formData.address,
        phone: formData.phone,
        payment_method: formData.payment_method,
        cart: cartItems,
        ...(formData.city?.trim() && { city: formData.city.trim() }),
        ...(formData.postal_code?.trim() && { postal_code: formData.postal_code.trim() }),
        ...(formData.payment_method === 'CREDIT_CARD' || formData.payment_method === 'DEBIT_CARD' ? {
          card_details: {
            card_number: formData.card_details?.card_number,
            expiry_month: formData.card_details?.expiry_month,
            expiry_year: formData.card_details?.expiry_year,
            cvv: formData.card_details?.cvv
          }
        } : {})
      };

      console.log('Sending checkout data:', JSON.stringify(checkoutData, null, 2));

      const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";
      // Log the stringified data to see exactly what's being sent
      const jsonData = JSON.stringify(checkoutData, null, 2);
      console.log('Sending checkout data (stringified):', jsonData);

      const response = await fetch(`${API_BASE}/api/checkout`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: jsonData,
      });

      const data = await response.json();
      console.log('Response:', { 
        status: response.status, 
        statusText: response.statusText,
        headers: Object.fromEntries(response.headers.entries()),
        data 
      });

      if (!response.ok) {
        if (response.status === 422) {
          const errorDetails = Array.isArray(data.detail) ? data.detail : [data.detail];
          console.error('Validation errors:', errorDetails);
          const errorMessage = errorDetails
            .map((error: any) => error?.msg || error || '')
            .filter(Boolean)
            .join('. ');
          throw new Error(errorMessage || 'Invalid form data. Please check your input.');
        }
        throw new Error(data?.message || 'Failed to place order');
      }

      clearCart();
      navigate('/checkout/success', { 
        state: { 
          orderId: data.order_id,
          message: data.message 
        } 
      });
    } catch (error) {
      console.error('Checkout error:', error);
      setError(error instanceof Error ? error.message : 'An error occurred during checkout');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-3xl mx-auto px-4 py-12">
        <div className="bg-white shadow-xl rounded-lg overflow-hidden">
          <div className="px-6 py-8">
            <h2 className="text-3xl font-bold text-gray-900 mb-8">Checkout</h2>
            <form onSubmit={handleSubmit} className="space-y-8">
        <div className="space-y-4">
          <div>
            <label htmlFor="name" className="block text-sm font-medium text-gray-700">
              Full Name
            </label>
            <input
              type="text"
              id="name"
              name="name"
              required
              value={formData.name}
              onChange={handleInputChange}
              className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500"
            />
          </div>

          <div>
            <label htmlFor="address" className="block text-sm font-medium text-gray-700">
              Address
            </label>
            <input
              type="text"
              id="address"
              name="address"
              required
              value={formData.address}
              onChange={handleInputChange}
              className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500"
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label htmlFor="city" className="block text-sm font-medium text-gray-700">
                City
              </label>
              <input
                type="text"
                id="city"
                name="city"
                value={formData.city}
                onChange={handleInputChange}
                className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500"
              />
            </div>

            <div>
              <label htmlFor="postal_code" className="block text-sm font-medium text-gray-700">
                Postal Code
              </label>
              <input
                type="text"
                id="postal_code"
                name="postal_code"
                value={formData.postal_code}
                onChange={handleInputChange}
                className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500"
              />
            </div>
          </div>

          <div>
            <label htmlFor="phone" className="block text-sm font-medium text-gray-700">
              Phone Number
            </label>
            <input
              type="tel"
              id="phone"
              name="phone"
              required
              value={formData.phone}
              onChange={handleInputChange}
              className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500"
            />
          </div>

          <div>
            <label htmlFor="payment_method" className="block text-sm font-medium text-gray-700">
              Payment Method
            </label>
            <div className="mt-1 space-y-2">
              {PAYMENT_METHODS.map(method => (
                <div key={method.id} className="relative flex items-start">
                  <div className="flex items-center h-5">
                    <input
                      id={method.id}
                      name="payment_method"
                      type="radio"
                      value={method.id}
                      checked={formData.payment_method === method.id}
                      onChange={handleInputChange}
                      className="h-4 w-4 text-indigo-600 border-gray-300 focus:ring-indigo-500"
                    />
                  </div>
                  <div className="ml-3">
                    <label htmlFor={method.id} className="font-medium text-gray-700">
                      {method.label}
                    </label>
                    <p className="text-gray-500 text-sm">{method.description}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Card Details Section */}
          {formData.payment_method !== 'COD' && (
            <div className="bg-gray-50 p-4 rounded-lg space-y-4">
              <h3 className="text-lg font-medium text-gray-900">Card Details</h3>
              
              <div>
                <label htmlFor="card_number" className="block text-sm font-medium text-gray-700">
                  Card Number
                </label>
                <input
                  type="text"
                  id="card_number"
                  name="card_details.card_number"
                  maxLength={16}
                  pattern="\d*"
                  required
                  placeholder="1234 5678 9012 3456"
                  value={formData.card_details?.card_number || ''}
                  onChange={(e) => setFormData(prev => ({
                    ...prev,
                    card_details: {
                      ...prev.card_details!,
                      card_number: e.target.value.replace(/\D/g, '').slice(0, 16)
                    }
                  }))}
                  className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500"
                />
              </div>

              <div className="grid grid-cols-3 gap-4">
                <div className="col-span-1">
                  <label htmlFor="expiry_month" className="block text-sm font-medium text-gray-700">
                    Month
                  </label>
                  <input
                    type="text"
                    id="expiry_month"
                    name="card_details.expiry_month"
                    maxLength={2}
                    pattern="\d*"
                    required
                    placeholder="MM"
                    value={formData.card_details?.expiry_month || ''}
                    onChange={(e) => setFormData(prev => ({
                      ...prev,
                      card_details: {
                        ...prev.card_details!,
                        expiry_month: e.target.value.replace(/\D/g, '').slice(0, 2)
                      }
                    }))}
                    className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500"
                  />
                </div>

                <div className="col-span-1">
                  <label htmlFor="expiry_year" className="block text-sm font-medium text-gray-700">
                    Year
                  </label>
                  <input
                    type="text"
                    id="expiry_year"
                    name="card_details.expiry_year"
                    maxLength={2}
                    pattern="\d*"
                    required
                    placeholder="YY"
                    value={formData.card_details?.expiry_year || ''}
                    onChange={(e) => setFormData(prev => ({
                      ...prev,
                      card_details: {
                        ...prev.card_details!,
                        expiry_year: e.target.value.replace(/\D/g, '').slice(0, 2)
                      }
                    }))}
                    className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500"
                  />
                </div>

                <div className="col-span-1">
                  <label htmlFor="cvv" className="block text-sm font-medium text-gray-700">
                    CVV
                  </label>
                  <input
                    type="text"
                    id="cvv"
                    name="card_details.cvv"
                    maxLength={4}
                    pattern="\d*"
                    required
                    placeholder="123"
                    value={formData.card_details?.cvv || ''}
                    onChange={(e) => setFormData(prev => ({
                      ...prev,
                      card_details: {
                        ...prev.card_details!,
                        cvv: e.target.value.replace(/\D/g, '').slice(0, 4)
                      }
                    }))}
                    className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500"
                  />
                </div>
              </div>
            </div>
          )}
        </div>

        {error && (
          <div className="rounded-md bg-red-50 p-4 mt-4">
            <div className="flex">
              <div className="flex-shrink-0">
                <X className="h-5 w-5 text-red-400" />
              </div>
              <div className="ml-3">
                <p className="text-sm font-medium text-red-800">{error}</p>
              </div>
            </div>
          </div>
        )}

        <div className="flex justify-between items-center mt-6">
          <button
            type="button"
            onClick={() => navigate(-1)}
            className="flex items-center text-gray-600 hover:text-gray-800"
          >
            <ArrowLeft className="h-5 w-5 mr-1" />
            Back
          </button>

          <button
            type="submit"
            disabled={loading}
            className={`
              flex items-center px-6 py-3 border border-transparent rounded-md shadow-sm text-base font-medium text-white
              ${loading 
                ? 'bg-gray-400 cursor-not-allowed' 
                : 'bg-indigo-600 hover:bg-indigo-700'}
            `}
          >
            {loading ? (
              <>Processing...</>
            ) : (
              <>
                <ShoppingBag className="h-5 w-5 mr-2" />
                Place Order
              </>
            )}
          </button>
        </div>
      </form>
          </div>
        </div>
      </div>
    </div>
  );
};
