import React, { useState } from 'react';
import { Product } from '../../types';
import { ShoppingCart, MessageCircle } from 'lucide-react';
import { useCart } from '../../contexts/CartContext';

interface ProductCardProps {
  product: Product;
  onOpenModal?: (product: Product) => void;
  onAskAbout?: (product: Product) => void;
}

export const ProductCard: React.FC<ProductCardProps> = ({ product, onOpenModal, onAskAbout }) => {
  const [adding, setAdding] = useState(false);
  const [added, setAdded] = useState(false);
  const { addToCart } = useCart();

  const handleAddToCart = async (e: React.MouseEvent) => {
    e.stopPropagation();
    
    setAdding(true);
    setAdded(false);
    await new Promise(res => setTimeout(res, 600));
    addToCart(product, 1);
    setAdding(false);
    setAdded(true);
    setTimeout(() => setAdded(false), 1200);
  };

  const handleAskAbout = (e: React.MouseEvent) => {
    e.stopPropagation();
    onAskAbout?.(product);
  };

  return (
    <div className="group relative bg-white rounded-xl shadow-md overflow-hidden hover:shadow-xl transition-shadow duration-300">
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
          
          {/* Available sizes and colors for product search */}
          <div className="mt-2 space-y-1">
            {Array.isArray(product.sizes) && product.sizes.length > 0 && (
              <div className="flex items-center gap-2">
                <span className="text-xs font-medium text-gray-600">Sizes:</span>
                <div className="flex flex-wrap gap-1">
                  {product.sizes.slice(0, 3).map((size, index) => (
                    <span key={index} className="text-xs bg-blue-100 text-blue-800 px-1 py-0.5 rounded">
                      {size}
                    </span>
                  ))}
                  {product.sizes.length > 3 && (
                    <span className="text-xs text-gray-500">+{product.sizes.length - 3} more</span>
                  )}
                </div>
              </div>
            )}
            {Array.isArray(product.colors) && product.colors.length > 0 && (
              <div className="flex items-center gap-2">
                <span className="text-xs font-medium text-gray-600">Colors:</span>
                <div className="flex flex-wrap gap-1">
                  {product.colors.slice(0, 3).map((color, index) => (
                    <span key={index} className="text-xs bg-purple-100 text-purple-800 px-1 py-0.5 rounded">
                      {color}
                    </span>
                  ))}
                  {product.colors.length > 3 && (
                    <span className="text-xs text-gray-500">+{product.colors.length - 3} more</span>
                  )}
                </div>
              </div>
            )}
          </div>
          
          <p className="mt-2 text-lg font-semibold text-gray-900">
            Rs. {product.price.toLocaleString()}
          </p>
        </div>
      </div>
      
      {/* Action Buttons */}
      <div className="absolute bottom-0 left-0 right-0 p-4 bg-gradient-to-t from-white via-white/90 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-300">
        <div className="flex gap-2">
          <button
            onClick={handleAddToCart}
            disabled={!product.inStock || adding}
            className={`flex-1 bg-gradient-to-r from-orange-500 to-pink-500 hover:from-orange-600 hover:to-pink-600 
              text-white text-sm font-semibold py-2 px-3 rounded-lg transition-all duration-300 
              flex items-center justify-center gap-1 ${!product.inStock || adding ? 'opacity-60 cursor-not-allowed' : ''}`}
          >
            {adding ? 'Adding...' : added ? 'Added!' : (
              <><ShoppingCart size={16} /> Add to Cart</>
            )}
          </button>
          
          <button
            onClick={handleAskAbout}
            className="flex-1 bg-gray-100 hover:bg-gray-200 text-gray-700 text-sm font-semibold 
              py-2 px-3 rounded-lg transition-all duration-300 flex items-center justify-center gap-1"
          >
            <MessageCircle size={16} /> Ask About
          </button>
        </div>
      </div>
    </div>
  );
};