import { useState, useCallback, useEffect } from 'react';
import { Message, Product, ChatState, ProductAction, ChatContext, ApiResponse } from '../types';
import { productsService } from '../services/products';
import { useCart } from '../contexts/CartContext';

// Helper function to ensure product data types are consistent
const ensureProductDataTypes = (product: any): Product => ({
  ...product,
  material: Array.isArray(product.material) ? product.material : (product.material ? [product.material] : []),
  tags: Array.isArray(product.tags) ? product.tags : (product.tags ? [product.tags] : []),
  colors: Array.isArray(product.colors) ? product.colors : (product.colors ? [product.colors] : []),
  occasion: Array.isArray(product.occasion) ? product.occasion : (product.occasion ? [product.occasion] : []),
  embellishment: Array.isArray(product.embellishment) ? product.embellishment : (product.embellishment ? [product.embellishment] : []),
  sizes: Array.isArray(product.sizes) ? product.sizes : (product.sizes ? [product.sizes] : []),
  imageUrl: Array.isArray(product.imageUrl) ? product.imageUrl : (product.imageUrl ? [product.imageUrl] : []),
  type: 'product_search' as const,
  currency: 'PKR'
});

// Helper function to convert backend cart data to frontend cart items
const convertCartDataToItems = (cartData: any): any[] => {
  if (!cartData) return [];
  
  // Handle both array format (new) and object format (old) for backward compatibility
  if (Array.isArray(cartData)) {
    return cartData.map((cartItem: any) => ({
      product: ensureProductDataTypes(cartItem.product),
      quantity: cartItem.quantity || 1,
      selectedColor: cartItem.selectedColor,
      selectedSize: cartItem.selectedSize
    }));
  } else if (typeof cartData === 'object') {
    // Handle old dictionary format for backward compatibility
    return Object.entries(cartData).map(([sku, item]: [string, any]) => {
      const cartItem = item as any;
      return {
        product: ensureProductDataTypes(cartItem.product),
        quantity: cartItem.quantity || 1,
        selectedColor: cartItem.color || cartItem.selectedColor,
        selectedSize: cartItem.size || cartItem.selectedSize
      };
    });
  }
  
  return [];
};

const fetchProducts = async (
  category: string,
  latitude: number | null,
  longitude: number | null,
  chat_history: { role: string; content: string; context?: any }[],
  cartData?: any
): Promise<Product[]> => {
  try {
    const data: ApiResponse = await productsService.queryAgent(
      `Show me all ${category} products`,
      chat_history,
      latitude || undefined,
      longitude || undefined,
      cartData
    );
    
    console.log("FetchProducts response:", data); // Debug log
    
    if (data?.products && Array.isArray(data.products)) {
      // Ensure all products have proper data types for backend compatibility
      const processedProducts = data.products.map(ensureProductDataTypes);
      return processedProducts;
    }
    
    return [];
  } catch (error) {
    console.error('Error in fetchProducts:', error);
    throw new Error('Failed to fetch products');
  }
};

export const useChat = () => {
  const { cart, addToCart, removeFromCart, updateQuantity, clearCart, syncCartFromBackend } = useCart();
  
  const [state, setState] = useState<ChatState>({
    messages: [
      {
        id: '1',
        content: "Welcome to Khaadi! I'm your personal shopping assistant...",
        sender: 'assistant',
        timestamp: new Date(),
        type: 'welcome',
        actions: [
          { type: 'product_search', label: 'Unstitched Collection', payload: { category: 'Unstitched' } },
          { type: 'product_search', label: 'Ready to Wear Collection', payload: { category: 'Ready to Wear' } },
          { type: 'product_search', label: 'Accessories', payload: { category: 'Accessories' } }
        ]
      }
    ],
    isTyping: false,
    currentQuery: '',
    cart: [],
    checkoutStep: 'idle'
  });

  const [latitude, setLatitude] = useState<number | null>(null);
  const [longitude, setLongitude] = useState<number | null>(null);
  const [city, setCity] = useState<string>('');
  const [locationPrompted, setLocationPrompted] = useState<boolean>(false);
  const [products, setProducts] = useState<Product[]>([]);
  const [productCache, setProductCache] = useState<Record<string, Product[]>>({});
  const [productsShownCount, setProductsShownCount] = useState<Record<string, number>>({});
  const [chatContext, setChatContext] = useState<ChatContext>({
    recent_products: [],
    last_product_query: '',
    last_product_inquired: undefined,
    conversation_turn: 0
  });

  const showProducts = (category: string, products: Product[], startFrom: number = 0, customMessage?: string) => {
    const countToShow = 5;
    const toShow = products.slice(startFrom, startFrom + countToShow);
    const showMore = startFrom + countToShow < products.length;

    // Ensure products in context have proper data types
    const contextProducts = products.slice(0, 5).map(ensureProductDataTypes);

    const message: Message = {
      id: Date.now().toString(),
      content: customMessage || `Here are some ${category} products:`,
      sender: 'assistant',
      timestamp: new Date(),
      type: 'product',
      products: toShow,
      actions: [{ type: 'product_search', label: 'Show More', payload: { category, showMore: true } }],
      context: {
        recent_products: contextProducts,
        last_product_query: `Show me all ${category} products`,
        last_product_inquired: chatContext.last_product_inquired,
        conversation_turn: chatContext.conversation_turn + 1
      }
    };

    setState(prev => ({
      ...prev,
      messages: [...prev.messages, message],
      isTyping: false
    }));

    // Update chat context with recent products
    setChatContext(prev => ({
      ...prev,
      recent_products: contextProducts,
      last_product_query: `Show me all ${category} products`,
      last_product_inquired: prev.last_product_inquired,
      conversation_turn: prev.conversation_turn + 1
    }));

    // Cache products for this category
    setProductCache(prev => ({
      ...prev,
      [category]: products
    }));

    // Track how many products we've shown for this category
    setProductsShownCount(prev => ({
      ...prev,
      [category]: startFrom + countToShow
    }));
  };

  const getConversationHistory = useCallback(() => {
    return state.messages
      .filter(msg => msg.sender === 'user' || msg.sender === 'assistant')
      .map(msg => ({
        role: msg.sender === 'user' ? 'user' : 'assistant',
        content: msg.content,
        context: msg.context
      }));
  }, [state.messages]);

  const handleAction = useCallback(async (action: ProductAction) => {
    const { type, payload } = action;
    
    if (type === 'product_search' && payload && payload.category) {
      const { category, showMore } = payload;
      
      if (showMore && productCache[category]) {
        const startFrom = productsShownCount[category] || 0;
        showProducts(category, productCache[category], startFrom);
      } else {
        try {
          // Get current cart data
          const currentCartData = {
            cart: cart,
            total: cart.reduce((sum, item) => sum + item.product.price * item.quantity, 0),
            itemCount: cart.reduce((sum, item) => sum + item.quantity, 0)
          };
          const fetched = await fetchProducts(category, latitude, longitude, getConversationHistory(), currentCartData);
          showProducts(category, fetched);
        } catch (error) {
          console.error('Error fetching products:', error);
          setState(prev => ({
            ...prev,
            messages: [...prev.messages, {
              id: Date.now().toString(),
              content: 'Sorry, I encountered an error while fetching products.',
              sender: 'assistant',
              timestamp: new Date(),
              type: 'text'
            }],
            isTyping: false
          }));
        }
      }
    }
  }, [latitude, longitude, productCache, productsShownCount, getConversationHistory, cart]);

  const sendMessage = useCallback(async (content: string) => {
    const userMessage: Message = {
      id: Date.now().toString(),
      content,
      sender: 'user',
      timestamp: new Date(),
      type: 'text'
    };

    setState(prev => ({
      ...prev,
      messages: [...prev.messages, userMessage],
      currentQuery: content,
      isTyping: true
    }));

    try {
      // Get current cart data from cart context
      const currentCartData = {
        cart: cart,
        total: cart.reduce((sum, item) => sum + item.product.price * item.quantity, 0),
        itemCount: cart.reduce((sum, item) => sum + item.quantity, 0)
      };

      const data: ApiResponse = await productsService.queryAgent(
        content,
        getConversationHistory(),
        latitude || undefined,
        longitude || undefined,
        currentCartData
      );
      
      console.log("API Response:", data); // Debug log
      
      const aiResponse = data?.answer || data?.message || '';

      if (!aiResponse && !data?.products) throw new Error("Empty response from assistant");

      // Update context if provided
      if (data?.context) {
        setChatContext({
                  recent_products: data.context.recent_products || [],
        last_product_query: data.context.last_product_query || '',
        last_product_inquired: data.context.last_product_inquired || undefined,
        conversation_turn: data.context.conversation_turn || 0
        });
      }

      // Sync cart if provided from backend
      if (data?.cart) {
        console.log("🛒 Syncing cart from backend:", data.cart);
        const cartItems = convertCartDataToItems(data.cart);
        syncCartFromBackend(cartItems);
      }

      const processedProducts = Array.isArray(data?.products)
        ? data.products.map((product: any) => ({
            sku: product.sku,
            id: product.sku,
            name: product.name,
            price: product.price,
            originalPrice: product.originalPrice,
            description: product.description,
            image: product.image || (Array.isArray(product.imageUrl) ? product.imageUrl[0] : product.imageUrl),
            imageUrl: product.imageUrl || [product.image],
            category: product.category,
            subcategory: product.subcategory,
            colors: product.colors || [],
            sizes: product.sizes || [],
            inStock: product.inStock ?? true,
            brand: product.brand || 'Khaadi',
            material: Array.isArray(product.material) ? product.material.join(', ') : product.material,
            type: 'product_search' as const,
            currency: 'PKR',
            tags: product.tags || []
          }))
        : [];

      // Check if we have cart items to display
      const cartItems = data?.cart ? convertCartDataToItems(data.cart) : [];

      if (processedProducts.length > 0) {
        const category = processedProducts[0]?.category || 'Products';
        const personalizedMessage = data?.message || `Here are some ${category} products:`;
        showProducts(category, processedProducts, 0, personalizedMessage);
      } else if (cartItems.length > 0) {
        // Display cart items as a message
        const cartMessage: Message = {
          id: Date.now().toString(),
          content: aiResponse || 'Here are the items in your cart:',
          sender: 'assistant',
          timestamp: new Date(),
          type: 'cart',
          cartItems: cartItems,
          context: {
            recent_products: data.context?.recent_products || [],
            last_product_query: data.context?.last_product_query || '',
            last_product_inquired: data.context?.last_product_inquired || undefined,
            conversation_turn: data.context?.conversation_turn || 0
          }
        };
        setState(prev => ({
          ...prev,
          messages: [...prev.messages, cartMessage],
          isTyping: false
        }));
      } else {
        console.log("=== Frontend Assistant Message Debug ===");
        console.log("API Response context length:", data.context?.recent_products?.length || 0);
        
        const assistantMessage: Message = {
          id: Date.now().toString(),
          content: aiResponse,
          sender: 'assistant',
          timestamp: new Date(),
          type: 'text',
          context: {
            recent_products: data.context?.recent_products || [],
            last_product_query: data.context?.last_product_query || '',
            last_product_inquired: data.context?.last_product_inquired || undefined,
            conversation_turn: data.context?.conversation_turn || 0
          }
        };
        setState(prev => ({
          ...prev,
          messages: [...prev.messages, assistantMessage],
          isTyping: false
        }));
      }

    } catch (error) {
      console.error("💥 AI Error:", error);
      setState(prev => ({
        ...prev,
        messages: [...prev.messages, {
          id: (Date.now() + 1).toString(),
          content: `⚠️ ${(error as any).message || "Sorry, no response from assistant."}`,
          sender: 'assistant',
          timestamp: new Date(),
          type: 'text'
        }],
        isTyping: false
      }));
    }
  }, [latitude, longitude, getConversationHistory, cart, syncCartFromBackend]);

  useEffect(() => {
    if (latitude === null && longitude === null && !locationPrompted && typeof window !== 'undefined' && navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (position) => {
          setLatitude(position.coords.latitude);
          setLongitude(position.coords.longitude);
        },
        () => {
          setLocationPrompted(true);
        }
      );
    }
  }, [latitude, longitude, locationPrompted]);

  useEffect(() => {
    const reverseGeocode = async (lat: number, lon: number): Promise<string> => {
      try {
        const url = `https://geocoding-api.open-meteo.com/v1/reverse?latitude=${lat}&longitude=${lon}&count=1`;
        const res = await fetch(url);
        const data = await res.json();
        return data?.results?.[0]?.name || '';
      } catch {
        return '';
      }
    };

    if (latitude !== null && longitude !== null) {
      reverseGeocode(latitude, longitude).then(setCity);
    }
  }, [latitude, longitude]);

  const askAboutProduct = useCallback((product: Product) => {
    const question = `Tell me more about ${product.name}. What are the available colors and sizes? Is it suitable for ${product.category.toLowerCase()} occasions?`;
    sendMessage(question);
  }, [sendMessage]);

  return {
    messages: state.messages,
    isTyping: state.isTyping,
    sendMessage,
    handleAction,
    askAboutProduct,
    latitude,
    longitude,
    city,
    setLatitude,
    setLongitude,
    setCity,
    locationPrompted,
    chatContext,
    cart: cart
  };
};
