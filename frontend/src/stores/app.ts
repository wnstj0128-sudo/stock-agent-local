import { create } from 'zustand';
type AppState={sidebarOpen:boolean; emergencyStop:boolean; toggleSidebar:()=>void; setEmergencyStop:(value:boolean)=>void};
export const useAppStore=create<AppState>((set)=>({sidebarOpen:true,emergencyStop:false,toggleSidebar:()=>set(s=>({sidebarOpen:!s.sidebarOpen})),setEmergencyStop:(value)=>set({emergencyStop:value})}));

