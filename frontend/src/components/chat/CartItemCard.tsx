import React, { useState } from 'react';
import { Product } from '../../types';
import { ShoppingCart, MessageCircle, Minus, Plus, Trash2 } from 'lucide-react';
import { useCart } from '../../contexts/CartContext';

interface CartItemCardProps {
  product: Product;
  quantity: number;
  selectedColor?: string;
  selectedSize?: string;
  onOpenModal?: (product: Product) => void;
  onAskAbout?: (product: Product) => void;
}

export const CartItemCard: React.FC<CartItemCardProps> = ({ 
  product, 
  quantity, 
  selectedColor, 
  selectedSize, 
  onOpenModal, 
  onAskAbout 
}) => {
  const [updating, setUpdating] = useState(false);
  const { updateQuantity, removeFromCart } = useCart();

  const handleQuantityChange = async (newQuantity: number) => {
    if (newQuantity < 1) return;
    
    setUpdating(true);
    await new Promise(res => setTimeout(res, 300));
    updateQuantity(product.id, newQuantity);
    setUpdating(false);
  };

  const handleRemove = async () => {
    setUpdating(true);
    await new Promise(res => setTimeout(res, 300));
    removeFromCart(product.id);
    setUpdating(false);
  };

  const handleAskAbout = (e: React.MouseEvent) => {
    e.stopPropagation();
    onAskAbout?.(product);
  };

  return (
    <div className="group relative bg-white rounded-xl shadow-md overflow-hidden hover:shadow-xl transition-shadow duration-300 border-2 border-orange-200">
      {/* Cart Badge */}
      <div className="absolute top-2 left-2 z-10">
        <div className="bg-gradient-to-r from-orange-500 to-pink-500 text-white text-xs font-bold px-2 py-1 rounded-full">
          🛒 Cart Item
        </div>
      </div>

      <div 
        className="cursor-pointer"
        onClick={() => onOpenModal?.(product)}
      >
        <div className="aspect-h-1 aspect-w-1 w-full overflow-hidden bg-gray-200 lg:aspect-none group-hover:opacity-75 lg:h-80">
          <img
            src={Array.isArray(product.imageUrl) ? product.imageUrl[0] : product.image}
            alt={product.name}
            className="h-full w-full object-cover object-center lg:h-full lg:w-full"
          />
        </div>
        <div className="px-4 py-3">
          <h3 className="text-sm font-medium text-gray-900">{product.title || product.name}</h3>
          <p className="mt-1 text-xs text-gray-400">sku: {product.sku || 'N/A'}</p>
          <p className="mt-1 text-sm text-gray-500 line-clamp-2">{product.description}</p>
          
          {/* Cart-specific info */}
          <div className="mt-2 space-y-1">
            {selectedColor && (
              <div className="flex items-center gap-2">
                <span className="text-xs font-medium text-gray-600">Color:</span>
                <span className="text-xs bg-gray-100 px-2 py-1 rounded">{selectedColor}</span>
              </div>
            )}
            {selectedSize && (
              <div className="flex items-center gap-2">
                <span className="text-xs font-medium text-gray-600">Size:</span>
                <span className="text-xs bg-gray-100 px-2 py-1 rounded">{selectedSize}</span>
              </div>
            )}
            <div className="flex items-center gap-2">
              <span className="text-xs font-medium text-gray-600">Quantity:</span>
              <span className="text-xs bg-orange-100 text-orange-800 px-2 py-1 rounded font-semibold">{quantity}</span>
            </div>
          </div>
          
          <p className="mt-2 text-lg font-semibold text-gray-900">
            Rs. {product.price.toLocaleString()}
          </p>
          <p className="text-sm text-orange-600 font-medium">
            Total: Rs. {(product.price * quantity).toLocaleString()}
          </p>
        </div>
      </div>
      
      {/* Action Buttons */}
      <div className="absolute bottom-0 left-0 right-0 p-4 bg-gradient-to-t from-white via-white/90 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-300">
        <div className="flex gap-2">
          {/* Quantity Controls */}
          <div className="flex-1 flex items-center justify-center gap-2 bg-gray-100 rounded-lg p-2">
            <button
              onClick={() => handleQuantityChange(quantity - 1)}
              disabled={updating || quantity <= 1}
              className="w-6 h-6 rounded-full bg-white border border-gray-300 flex items-center justify-center hover:bg-gray-50 disabled:opacity-50"
            >
              <Minus size={12} />
            </button>
            <span className="text-sm font-medium min-w-[20px] text-center">{quantity}</span>
            <button
              onClick={() => handleQuantityChange(quantity + 1)}
              disabled={updating}
              className="w-6 h-6 rounded-full bg-white border border-gray-300 flex items-center justify-center hover:bg-gray-50"
            >
              <Plus size={12} />
            </button>
          </div>
          
          {/* Remove Button */}
          <button
            onClick={handleRemove}
            disabled={updating}
            className="flex-1 bg-red-500 hover:bg-red-600 text-white text-sm font-semibold 
              py-2 px-3 rounded-lg transition-all duration-300 flex items-center justify-center gap-1"
          >
            <Trash2 size={16} /> Remove
          </button>
          
          {/* Ask About Button */}
          <button
            onClick={handleAskAbout}
            className="flex-1 bg-gray-100 hover:bg-gray-200 text-gray-700 text-sm font-semibold 
              py-2 px-3 rounded-lg transition-all duration-300 flex items-center justify-center gap-1"
          >
            <MessageCircle size={16} /> Ask
          </button>
        </div>
      </div>
    </div>
  );
}; 