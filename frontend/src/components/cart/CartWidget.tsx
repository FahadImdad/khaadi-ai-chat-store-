import React, { useState } from 'react';
import { ShoppingBag, X, ChevronRight, Plus, Minus, Trash2 } from 'lucide-react';
import { useCart } from '../../contexts/CartContext';
import { useNavigate } from 'react-router-dom';

export const CartWidget: React.FC = () => {
  const [isOpen, setIsOpen] = useState(false);
  const { cart, total, itemCount, removeFromCart, updateQuantity } = useCart();
  const navigate = useNavigate();

  const handleCheckout = () => {
    setIsOpen(false);
    navigate('/checkout');
  };

  if (itemCount === 0) {
    return (
      <button
        className="fixed top-4 right-4 p-2 rounded-full bg-black text-white hover:bg-gray-800 transition-colors"
        onClick={() => setIsOpen(true)}
      >
        <ShoppingBag size={24} />
      </button>
    );
  }

  return (
    <>
      <button
        className="fixed top-4 right-4 p-2 rounded-full bg-black text-white hover:bg-gray-800 transition-colors"
        onClick={() => setIsOpen(true)}
      >
        <div className="relative">
          <ShoppingBag size={24} />
          <span className="absolute -top-2 -right-2 bg-red-500 text-white text-xs rounded-full h-5 w-5 flex items-center justify-center">
            {itemCount}
          </span>
        </div>
      </button>

      {isOpen && (
        <div className="fixed inset-0 z-50 overflow-hidden">
          <div className="absolute inset-0 bg-black bg-opacity-50" onClick={() => setIsOpen(false)} />
          
          <div className="absolute right-0 top-0 h-full w-full max-w-md bg-white shadow-xl">
            <div className="flex flex-col h-full">
              {/* Header */}
              <div className="flex items-center justify-between p-4 border-b">
                <h2 className="text-lg font-semibold">Shopping Cart ({itemCount})</h2>
                <button onClick={() => setIsOpen(false)} className="p-2 hover:bg-gray-100 rounded-full">
                  <X size={20} />
                </button>
              </div>

              {/* Cart Items */}
              <div className="flex-1 overflow-y-auto py-4">
                {cart.map((item) => (
                  <div key={`${item.product.id}-${item.selectedColor}-${item.selectedSize}`} className="flex px-4 py-2">
                    <img
                      src={Array.isArray(item.product.imageUrl) ? item.product.imageUrl[0] : item.product.image}
                      alt={item.product.name}
                      className="w-20 h-20 object-cover rounded bg-gray-100"
                    />
                    <div className="ml-4 flex-1">
                      <h3 className="font-medium">{item.product.title || item.product.name}</h3>
                      <p className="text-xs text-gray-500">sku: {item.product.sku || 'N/A'}</p>
                      <p className="text-sm text-gray-700">Rs. {item.product.price.toLocaleString()}</p>
                      {item.selectedColor && (
                        <p className="text-sm text-gray-500">Color: {item.selectedColor}</p>
                      )}
                      {item.selectedSize && (
                        <p className="text-sm text-gray-500">Size: {item.selectedSize}</p>
                      )}
                      <div className="flex items-center mt-2">
                        <button
                          onClick={() => updateQuantity(item.product.id, Math.max(0, item.quantity - 1))}
                          className="p-1 hover:bg-gray-100 rounded"
                        >
                          <Minus size={16} />
                        </button>
                        <span className="mx-2">{item.quantity}</span>
                        <button
                          onClick={() => updateQuantity(item.product.id, item.quantity + 1)}
                          className="p-1 hover:bg-gray-100 rounded"
                        >
                          <Plus size={16} />
                        </button>
                        <button
                          onClick={() => removeFromCart(item.product.id)}
                          className="ml-auto p-1 hover:bg-gray-100 rounded text-red-500"
                        >
                          <Trash2 size={16} />
                        </button>
                      </div>
                    </div>
                  </div>
                ))}
              </div>

              {/* Footer */}
              <div className="border-t p-4">
                <div className="flex justify-between mb-4">
                  <span className="font-semibold">Total</span>
                  <span className="font-semibold">Rs. {total.toLocaleString()}</span>
                </div>
                <button
                  onClick={handleCheckout}
                  className="w-full bg-black text-white py-3 rounded-lg hover:bg-gray-800 transition-colors flex items-center justify-center"
                >
                  Proceed to Checkout
                  <ChevronRight size={20} className="ml-2" />
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
};
