import { useForm } from 'react-hook-form';
import { useMutation } from '@tanstack/react-query';
import ReactECharts from 'echarts-for-react';
import { Button, Card, CardContent, Grid, TextField, Typography } from '@mui/material';
import { api } from '../api/client';
import { Metric, Page } from '../components/Common';

type Form = { initial_capital: number; max_holding_days: number; slippage_rate: number };

export function BacktestsPage() {
  const { register, handleSubmit } = useForm<Form>({ defaultValues: { initial_capital: 100000000, max_holding_days: 20, slippage_rate: .001 } });
  const run = useMutation({ mutationFn: (v: Form) => api.post('/backtests', { ...v, conditions: [{ field: 'cross_up_ma5_ma20', operator: 'eq', value: true }] }) });
  const r = run.data?.data.result;
  return <Page title="백테스트" subtitle="당일 확정 신호는 다음 거래일 시가에만 체결됩니다">
    <Card><CardContent component="form" noValidate onSubmit={handleSubmit(v => run.mutate(v))}>
      <Grid container spacing={2}>
        <Grid size={{ xs: 12, md: 3 }}><TextField label="초기 자금" type="number" fullWidth {...register('initial_capital', { valueAsNumber: true })} /></Grid>
        <Grid size={{ xs: 12, md: 3 }}><TextField label="최대 보유일" type="number" fullWidth {...register('max_holding_days', { valueAsNumber: true })} /></Grid>
        <Grid size={{ xs: 12, md: 3 }}><TextField label="슬리피지" type="number" fullWidth inputProps={{ step: 'any' }} {...register('slippage_rate', { valueAsNumber: true })} /></Grid>
        <Grid size={{ xs: 12, md: 3 }}><Button fullWidth sx={{ height: 56 }} variant="contained" type="submit" disabled={run.isPending}>{run.isPending ? '실행 중…' : '백테스트 실행'}</Button></Grid>
      </Grid>
    </CardContent></Card>
    {r && <><Grid container spacing={2} mt={1}>{[['총수익률', `${(r.total_return * 100).toFixed(2)}%`], ['최대낙폭', `${(r.max_drawdown * 100).toFixed(2)}%`], ['승률', `${(r.win_rate * 100).toFixed(1)}%`], ['거래 횟수', r.trade_count]].map(x => <Grid size={{ xs: 6, md: 3 }} key={x[0]}><Metric label={String(x[0])} value={x[1]} /></Grid>)}</Grid>
      <Card sx={{ mt: 2 }}><CardContent><Typography fontWeight={800}>자산 곡선</Typography><ReactECharts style={{ height: 320 }} option={{ xAxis: { type: 'category', data: r.equity_curve.map((x: any) => x.date) }, yAxis: { type: 'value', scale: true }, series: [{ type: 'line', showSymbol: false, data: r.equity_curve.map((x: any) => x.equity), lineStyle: { color: '#5271ff' } }], tooltip: { trigger: 'axis' } }} /></CardContent></Card></>}
  </Page>;
}
