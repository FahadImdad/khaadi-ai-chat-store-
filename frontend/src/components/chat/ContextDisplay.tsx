import React from 'react';
import { ChatContext } from '../../types';

interface ContextDisplayProps {
  context: ChatContext;
  isVisible: boolean;
  onClose: () => void;
}

export const ContextDisplay: React.FC<ContextDisplayProps> = ({ context, isVisible, onClose }) => {
  if (!isVisible || !context.recent_products.length) return null;

  return (
    <div className="fixed bottom-20 right-4 bg-white rounded-lg shadow-lg border border-gray-200 p-4 max-w-sm z-50">
      <div className="flex justify-between items-center mb-2">
        <h3 className="text-sm font-semibold text-gray-700">Recent Products</h3>
        <button
          onClick={onClose}
          className="text-gray-400 hover:text-gray-600 text-sm"
        >
          ×
        </button>
      </div>
      
      <div className="space-y-2">
        {context.recent_products.slice(0, 3).map((product, index) => (
          <div key={product.sku} className="flex items-center space-x-2 text-xs">
            <span className="text-gray-500">{index + 1}.</span>
            <span className="font-medium text-gray-700">{product.name}</span>
            <span className="text-green-600">${product.price}</span>
          </div>
        ))}
      </div>
      
      {context.last_product_query && (
        <div className="mt-2 pt-2 border-t border-gray-100">
          <p className="text-xs text-gray-500">
            Last search: "{context.last_product_query}"
          </p>
        </div>
      )}
      
      <div className="mt-2 text-xs text-gray-400">
        Turn: {context.conversation_turn}
      </div>
    </div>
  );
}; 