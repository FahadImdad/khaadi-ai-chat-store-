export interface Product {
  type: 'add_to_cart' | 'view_cart' | 'checkout' | 'view_details' | 'continue_shopping' | 'provide_address' | 'confirm_payment' | 'place_order' | 'product_search';
  productId?: string;
  payload?: { category?: string } | Record<string, any>;
  id: string;
  sku: string;
  name: string;
  title?: string;
  price: number;
  originalPrice?: number;
  discount?: number;
  currency: string;
  category: string;
  subcategory?: string;
  description: string;
  image?: string;
  imageUrl?: string | string[];
  colors: string[];
  sizes: string[];
  inStock: boolean;
  selected?: boolean;
  tags: string[];
  material?: string[];
  brand?: string;
  occasion?: string[];
  sleeveType?: string;
  neckline?: string;
  fit?: string;
  embellishment?: string[];
  rating?: number;
  reviewCount?: number;
  productUrl?: string;
}

export interface CartItem {
  product: Product;
  quantity: number;
  selectedColor?: string;
  selectedSize?: string;
}

export interface ProductAction {
  type: 'add_to_cart' | 'view_cart' | 'checkout' | 'view_details' | 'continue_shopping' | 'provide_address' | 'confirm_payment' | 'place_order' | 'product_search';
  label: string;
  productId?: string;
  payload?: { category?: string; showMore?: boolean; };
  product?: Product; // Added for action buttons to access product image
}

export interface ShippingAddress {
  fullName: string;
  phone: string;
  address: string;
  city: string;
  postalCode: string;
}

// New interface for context information from backend
export interface ChatContext {
  recent_products: Product[];
  last_product_query: string;
  last_product_inquired?: { sku: string; name: string }; // Track last product inquired about
  conversation_turn: number;
}

export interface Message {
  id: string;
  content: string;
  sender: 'user' | 'assistant';
  timestamp: Date;
  products?: Product[];
  cartItems?: Array<{
    product: Product;
    quantity: number;
    selectedColor?: string;
    selectedSize?: string;
  }>;
  actions?: ProductAction[];
  type: 'text' | 'product' | 'welcome' | 'cart' | 'checkout' | 'order_confirmation';
  isStreaming?: boolean;
  context?: ChatContext; // Add context to messages
}

export interface ChatState {
  messages: Message[];
  isTyping: boolean;
  currentQuery: string;
  cart: CartItem[];
  checkoutStep: 'idle' | 'address' | 'payment' | 'confirmed';
  shippingAddress?: ShippingAddress;
  orderNumber?: string;
  context?: ChatContext; // Add context to chat state
}

export interface ChatMessage {
  role: 'system' | 'user' | 'assistant';
  content: string;
}

// New interface for API response with context
export interface ApiResponse {
  products?: Product[];
  answer?: string;
  error?: string;
  message?: string;
  context?: ChatContext;
  cart?: any; // Cart data from backend: {sku: {"product": {...}, "quantity": int, "size": str, "color": str}}
}