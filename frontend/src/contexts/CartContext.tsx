import { createContext, useContext, useReducer, useEffect } from 'react';
import { Product } from '../types';

interface CartItem {
  product: Product;
  quantity: number;
  selectedColor?: string;
  selectedSize?: string;
}

interface CartContextType {
  cart: CartItem[];
  addToCart: (product: Product, quantity: number, selectedColor?: string, selectedSize?: string) => void;
  removeFromCart: (productId: string) => void;
  updateQuantity: (productId: string, quantity: number) => void;
  clearCart: () => void;
  syncCartFromBackend: (cartItems: any[]) => void;
  total: number;
  itemCount: number;
}

interface CartAction {
  type: 'ADD_TO_CART' | 'REMOVE_FROM_CART' | 'UPDATE_QUANTITY' | 'CLEAR_CART' | 'SYNC_CART';
  payload?: any;
}

const CartContext = createContext<CartContextType | null>(null);

const cartReducer = (state: CartItem[], action: CartAction): CartItem[] => {
  switch (action.type) {
    case 'ADD_TO_CART':
      const { product, quantity, selectedColor, selectedSize } = action.payload;
      
      // Check if item exists with same product, color, and size
      const existingItemIndex = state.findIndex(item => 
        item.product.id === product.id && 
        item.selectedColor === selectedColor && 
        item.selectedSize === selectedSize
      );
      
      if (existingItemIndex > -1) {
        return state.map((item, index) => {
          if (index === existingItemIndex) {
            return {
              ...item,
              quantity: item.quantity + quantity
            };
          }
          return item;
        });
      }
      
      return [...state, { product, quantity, selectedColor, selectedSize }];

    case 'REMOVE_FROM_CART':
      return state.filter(item => item.product.id !== action.payload);
    
    case 'UPDATE_QUANTITY':
      return state.map(item =>
        item.product.id === action.payload.productId
          ? { ...item, quantity: action.payload.quantity }
          : item
      );
    
    case 'CLEAR_CART':
      return [];
    
    case 'SYNC_CART':
      // Replace entire cart with backend data
      return action.payload.map((item: any) => ({
        product: {
          ...item.product,
          id: item.product.sku || item.product.id,
          sku: item.product.sku || item.product.id
        },
        quantity: item.quantity || 1,
        selectedColor: item.selectedColor || item.color,
        selectedSize: item.selectedSize || item.size
      }));
    
    default:
      return state;
  }
}

export function CartProvider({ children }: { children: React.ReactNode }) {
  const [cart, dispatch] = useReducer(cartReducer, [], () => {
    if (typeof window !== 'undefined') {
      const saved = localStorage.getItem('cart');
      if (saved) {
        const parsedCart = JSON.parse(saved);
        // Fix any missing SKUs in stored cart items
        return parsedCart.map((item: CartItem) => ({
          ...item,
          product: {
            ...item.product,
            id: item.product.sku || item.product.id,
            sku: item.product.sku || item.product.id
          }
        }));
      }
      return [];
    }
    return [];
  });

  useEffect(() => {
    localStorage.setItem('cart', JSON.stringify(cart));
  }, [cart]);

  const total = cart.reduce(
    (sum, item) => sum + item.product.price * item.quantity,
    0
  );

  const itemCount = cart.reduce((sum, item) => sum + item.quantity, 0);

  const addToCart = (
    product: Product,
    quantity: number,
    selectedColor?: string,
    selectedSize?: string
  ) => {
    console.log("🛒 Adding to cart:", { product: product.name, quantity, selectedColor, selectedSize });
    
    // Ensure we have both id and sku
    const productWithSku = {
      ...product,
      id: product.sku || product.id, // Use SKU as ID if missing
      sku: product.sku || product.id  // Use ID as SKU if missing
    };

    dispatch({
      type: 'ADD_TO_CART',
      payload: { product: productWithSku, quantity, selectedColor, selectedSize },
    });
  };

  const removeFromCart = (productId: string) => {
    dispatch({ type: 'REMOVE_FROM_CART', payload: productId });
  };

  const updateQuantity = (productId: string, quantity: number) => {
    dispatch({
      type: 'UPDATE_QUANTITY',
      payload: { productId, quantity },
    });
  };

  const clearCart = () => {
    dispatch({ type: 'CLEAR_CART' });
  };

  const syncCartFromBackend = (cartItems: any[]) => {
    console.log("🛒 Syncing cart from backend:", cartItems);
    dispatch({
      type: 'SYNC_CART',
      payload: cartItems,
    });
  };

  return (
    <CartContext.Provider
      value={{
        cart,
        addToCart,
        removeFromCart,
        updateQuantity,
        clearCart,
        syncCartFromBackend,
        total,
        itemCount,
      }}
    >
      {children}
    </CartContext.Provider>
  );
}

export function useCart() {
  const context = useContext(CartContext);
  if (!context) {
    throw new Error('useCart must be used within a CartProvider');
  }
  return context;
}
