import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios';
import { useAuthStore } from '@/store/auth-store';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = useAuthStore.getState().token;
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    // Handle 401 Unauthorized globally
    if (error.response?.status === 401) {
      // Future implementation: token refresh logic goes here
      // If refresh fails or not implemented:
      useAuthStore.getState().logout();
      if (typeof window !== 'undefined') {
        window.location.href = '/';
      }
    }

    return Promise.reject(error);
  }
);

import { Event, EventIntelligence, EventReasoning } from '@/types/events';
import { SearchResponse } from '@/types/search';
import { CompanyIntelligence } from '@/types/company';

export const eventsApi = {
  getLatestEvents: async (): Promise<{ items: Event[], total: number }> => {
    const { data } = await api.get<{ items: Event[], total: number }>('/events/latest');
    return data;
  },

  getEvent: async (id: string | number): Promise<Event> => {
    const { data } = await api.get<Event>(`/events/${id}`);
    return data;
  },

  getEventIntelligence: async (id: string | number): Promise<EventIntelligence> => {
    const { data } = await api.get<EventIntelligence>(`/events/${id}/intelligence`);
    return data;
  },

  getEventReasoning: async (id: string | number): Promise<EventReasoning> => {
    const { data } = await api.get<EventReasoning>(`/events/${id}/reasoning`);
    return data;
  },
};

export const searchApi = {
  search: async (query: string, types?: string[]): Promise<SearchResponse> => {
    const params = new URLSearchParams();
    params.append('query', query);
    if (types && types.length > 0) {
      types.forEach(t => params.append('types', t));
    }
    const { data } = await api.get<SearchResponse>(`/search?${params.toString()}`);
    return data;
  },
};

export const companyApi = {
  getCompanyIntelligence: async (identifier: string): Promise<CompanyIntelligence> => {
    const { data } = await api.get<CompanyIntelligence>(`/companies/${identifier}/intelligence`);
    return data;
  },
};

