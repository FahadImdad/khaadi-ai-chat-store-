import { Product } from '../types';

interface BackendProduct {
  sku: string;
  name: string;
  price: number;
  currency: string;
  category: string;
  subcategory?: string;
  description: string;
  image?: string;
  imageUrl?: string | string[];
  colors: string[];
  sizes: string[];
  inStock: boolean;
  tags: string[];
  type: 'add_to_cart' | 'view_cart' | 'checkout' | 'view_details' | 'continue_shopping' | 'provide_address' | 'confirm_payment' | 'place_order' | 'product_search';
  productId?: string;
}

export function mapBackendProduct(backendProduct: BackendProduct): Product {
  return {
    ...backendProduct,
    id: backendProduct.sku,
    sku: backendProduct.sku
  };
}
