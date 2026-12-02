import axios from 'axios';
export const api = axios.create({baseURL:'/api/v1',timeout:120000});
export const getData = async <T,>(url:string):Promise<T> => (await api.get<T>(url)).data;

