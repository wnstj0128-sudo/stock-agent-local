import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { ThemeProvider, createTheme } from '@mui/material';
import { StrategiesPage } from '../pages/StrategiesPage';
import { ScannerPage } from '../pages/ScannerPage';
import { BacktestsPage } from '../pages/BacktestsPage';
import { ModelsPage } from '../pages/ModelsPage';
import { PaperPage } from '../pages/PaperPage';
import { RiskPage } from '../pages/RiskPage';
import { DashboardPage } from '../pages/Dashboard';
import { api, getData } from '../api/client';

vi.mock('../api/client',()=>({api:{post:vi.fn(),put:vi.fn()},getData:vi.fn()}));
const wrap=(ui:React.ReactNode)=>render(<ThemeProvider theme={createTheme()}><QueryClientProvider client={new QueryClient({defaultOptions:{queries:{retry:false}}})}><MemoryRouter>{ui}</MemoryRouter></QueryClientProvider></ThemeProvider>);
beforeEach(()=>vi.clearAllMocks());
afterEach(()=>cleanup());

describe('Stock Agent Lab pages',()=>{
  it('adds and removes strategy conditions',async()=>{vi.mocked(getData).mockResolvedValue([]);wrap(<StrategiesPage/>);expect(screen.getAllByLabelText('조건 삭제')).toHaveLength(1);fireEvent.click(screen.getByText('조건 추가'));expect(screen.getAllByLabelText('조건 삭제')).toHaveLength(2);fireEvent.click(screen.getAllByLabelText('조건 삭제')[1]);expect(screen.getAllByLabelText('조건 삭제')).toHaveLength(1)});
  it('renders scanner results',async()=>{vi.mocked(api.post).mockResolvedValue({data:{count:1,items:[{symbol:'005930',market:'KR',close:80000,volume_ratio:2.2,rsi14:61}]}} as any);wrap(<ScannerPage/>);fireEvent.click(screen.getByText('조건검색 실행'));expect(await screen.findByText('005930')).toBeInTheDocument()});
  it('submits backtest form',async()=>{vi.mocked(api.post).mockResolvedValue({data:{result:{total_return:.1,max_drawdown:-.03,win_rate:.6,trade_count:10,equity_curve:[]}}} as any);wrap(<BacktestsPage/>);fireEvent.click(screen.getByText('백테스트 실행'));expect(await screen.findByText('10.00%')).toBeInTheDocument()});
  it('shows champion model state',async()=>{vi.mocked(getData).mockResolvedValue([{id:1,status:'CHAMPION',payload:{version:'mock-v1',horizons:[5,20,60],features:['rsi14']}}]);wrap(<ModelsPage/>);expect(await screen.findByText('CHAMPION')).toBeInTheDocument()});
  it('shows paper order inputs',async()=>{vi.mocked(getData).mockImplementation(async(url:string)=>url.includes('accounts')?[{id:1,name:'Lab',cash:1000000}]:[]);wrap(<PaperPage/>);expect(await screen.findByLabelText('종목 코드')).toBeInTheDocument();expect(screen.getByText('위험 검증 후 주문')).toBeInTheDocument()});
  it('shows editable risk settings',async()=>{vi.mocked(getData).mockResolvedValue({max_position_weight:.05,max_invested_weight:.3,max_positions:5,max_new_orders_daily:3,max_daily_loss:.01,max_sector_weight:.15,max_quote_age_seconds:300});wrap(<RiskPage/>);expect(await screen.findByLabelText('종목당 최대 비중')).toBeInTheDocument();expect(screen.getByText('변경 및 감사 로그 기록')).toBeInTheDocument()});
  it('shows API connection failure',async()=>{vi.mocked(getData).mockRejectedValue(new Error('offline'));wrap(<DashboardPage/>);expect(await screen.findByText(/백엔드 API에 연결할 수 없습니다/)).toBeInTheDocument()});
});
