import {
  ProductDetail, PriceObservation, SchedulerInfo, TelegramSettings,
  NotificationEvent, CheckNowResponse, Retailer, ProductListing
} from '../types';

const API_BASE = '/api';

async function fetchJson<T>(url: string, options?: RequestInit): Promise<T> {
  const resp = await fetch(url, {
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
    ...options,
  });

  if (!resp.ok) {
    const errText = await resp.text();
    throw new Error(`API Error (${resp.status}): ${errText}`);
  }

  if (resp.status === 204) {
    return {} as T;
  }

  return resp.json();
}

export const api = {
  getProducts: () => fetchJson<ProductDetail[]>(`${API_BASE}/products`),
  
  getProduct: (id: number) => fetchJson<ProductDetail>(`${API_BASE}/products/${id}`),
  
  createProduct: (data: any) => fetchJson<ProductDetail>(`${API_BASE}/products`, {
    method: 'POST',
    body: JSON.stringify(data),
  }),

  quickAddProduct: (input: string, targetPrice?: number, maxPrice?: number) =>
    fetchJson<ProductDetail>(`${API_BASE}/products/quick-add`, {
      method: 'POST',
      body: JSON.stringify({
        input,
        target_price: targetPrice,
        max_price: maxPrice,
      }),
    }),

  getProductPrices: (id: number, days: string = '30') =>
    fetchJson<PriceObservation[]>(`${API_BASE}/products/${id}/prices?days=${days}`),

  triggerProductCheck: (id: number) =>
    fetchJson<CheckNowResponse>(`${API_BASE}/products/${id}/check`, { method: 'POST' }),

  triggerCheckAll: () =>
    fetchJson<{ status: string; message: string; results: CheckNowResponse[] }>(`${API_BASE}/telegram/check-now`, { method: 'POST' }),

  getSchedulerInfo: () => fetchJson<SchedulerInfo>(`${API_BASE}/stats/scheduler`),

  getTelegramSettings: () => fetchJson<TelegramSettings>(`${API_BASE}/settings`),

  updateTelegramSettings: (data: TelegramSettings) =>
    fetchJson<TelegramSettings>(`${API_BASE}/settings`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  testTelegram: (data: TelegramSettings) =>
    fetchJson<{ success: boolean; message: string }>(`${API_BASE}/telegram/test`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  getNotifications: () => fetchJson<NotificationEvent[]>(`${API_BASE}/stats/notifications`),

  getRetailers: () => fetchJson<Retailer[]>(`${API_BASE}/retailers`),

  createListing: (data: any) => fetchJson<ProductListing>(`${API_BASE}/retailers/listings`, {
    method: 'POST',
    body: JSON.stringify(data),
  }),
};
