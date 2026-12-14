import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api';
const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
    'CF-Access-Client-Id': import.meta.env.VITE_CF_ACCESS_CLIENT_ID || '',
    'CF-Access-Client-Secret': import.meta.env.VITE_CF_ACCESS_CLIENT_SECRET || '',
  },
});

export const api = {
  getLocations: () => apiClient.get('/locations/'),
  createLocation: (data) => apiClient.post('/locations/', data),
  updateLocation: (id, data) => apiClient.put(`/locations/${id}`, data),
  deleteLocation: (id) => apiClient.delete(`/locations/${id}`),
  getLocationItems: (id) => apiClient.get(`/locations/${id}/items`),
  getLocationPrintPayload: (id) => apiClient.get(`/locations/${id}/print-payload/`),

  getCategories: () => apiClient.get('/categories/'),
  createCategory: (data) => apiClient.post('/categories/', data),
  updateCategory: (id, data) => apiClient.put(`/categories/${id}`, data),
  duplicateCategory: (id) => apiClient.post(`/categories/${id}/duplicate`),
  deleteCategory: (id) => apiClient.delete(`/categories/${id}`),

  getItems: (categoryId = null) => {
    const params = categoryId ? { category_id: categoryId } : {};
    return apiClient.get('/items/', { params });
  },
  searchItems: (query, categoryId = null) => {
    const params = { q: query };
    if (categoryId) params.category_id = categoryId;
    return apiClient.get('/items/search/', { params });
  },
  createItem: (data) => apiClient.post('/items/', data),
  updateItem: (id, data) => apiClient.put(`/items/${id}`, data),
  deleteItem: (id) => apiClient.delete(`/items/${id}`),
  getItemPrintPayload: (itemId) => apiClient.get(`/items/${itemId}/print-payload/`),

  recordItemUsage: (itemId, data) => apiClient.post(`/items/${itemId}/usage/`, data),
  getItemUsageLogs: (itemId) => apiClient.get(`/items/${itemId}/usage/`),

  scanLookup: (qrCode) => apiClient.get(`/scan/${encodeURIComponent(qrCode)}`),

  analyzeImage: (formData) => apiClient.post('/ai/analyze-image/', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  }),
  getSettings: () => apiClient.get('/settings/'),
  updateSettings: (data) => apiClient.post('/settings/', data),
};