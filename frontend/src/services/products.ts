import { ApiResponse, ChatContext } from '../types';

export const productsService = {
  async fetchProducts() {
    try {
      const res = await fetch(`${import.meta.env.VITE_API_BASE_URL}/api/products/`);
      
      if (!res.ok) {
        throw new Error(`Failed to fetch products: ${res.status}`);
      }

      return res.json();
    } catch (error) {
      console.error('Error fetching products:', error);
      throw error;
    }
  },

  async queryAgent(message: string, chatHistory: any[] = [], latitude?: number, longitude?: number, cartData?: any): Promise<ApiResponse> {
    try {
      const res = await fetch(`${import.meta.env.VITE_API_BASE_URL}/api/chat/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: message,
          chat_history: chatHistory,
          latitude: latitude,
          longitude: longitude,
          cart_data: cartData
        })
      });
      
      if (!res.ok) {
        throw new Error(`Failed to query agent: ${res.status}`);
      }

      const data = await res.json();
      console.log("Raw API response:", data); // Debug log
      
      // Transform the response to match the expected ApiResponse format
      if (data.reply && typeof data.reply === 'object' && 'products' in data.reply) {
        // Product response
        const transformed = {
          products: data.reply.products,
          message: data.reply.message,
          context: data.reply.context,
          cart: data.reply.cart
        };
        console.log("Transformed product response:", transformed); // Debug log
        return transformed;
      } else if (data.reply && typeof data.reply === 'object' && 'text' in data.reply) {
        // TextResponse with context
        const transformed = {
          answer: data.reply.text,
          context: data.reply.context,
          cart: data.reply.cart
        };
        console.log("Transformed TextResponse:", transformed); // Debug log
        return transformed;
      } else if (typeof data.reply === 'string') {
        // Simple text response (fallback)
        const transformed = {
          answer: data.reply
        };
        console.log("Transformed simple text response:", transformed); // Debug log
        return transformed;
      }
      
      console.log("Returning raw data:", data); // Debug log
      return data;
    } catch (error) {
      console.error('Error querying agent:', error);
      throw error;
    }
  },

  async checkout(data: any): Promise<any> {
    try {
      const res = await fetch(`${import.meta.env.VITE_API_BASE_URL}/api/billing-checkout`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
      });
      
      if (!res.ok) {
        throw new Error(`Failed to process checkout: ${res.status}`);
      }

      return res.json();
    } catch (error) {
      console.error('Error processing checkout:', error);
      throw error;
    }
  }
};
