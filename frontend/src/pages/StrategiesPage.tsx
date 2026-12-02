import { useFieldArray, useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Button, Card, CardContent, IconButton, MenuItem, Stack, TextField, Typography } from '@mui/material';
import { Add, Delete } from '@mui/icons-material';
import { api, getData } from '../api/client';
import { Page } from '../components/Common';

const schema = z.object({
  name: z.string().min(2),
  conditions: z.array(z.object({ field: z.string(), operator: z.string(), value: z.number() })).min(1),
});
type Form = z.infer<typeof schema>;

export function StrategiesPage() {
  const qc = useQueryClient();
  const list = useQuery({ queryKey: ['strategies'], queryFn: () => getData<any[]>('/strategies') });
  const { register, control, handleSubmit } = useForm<Form>({ resolver: zodResolver(schema), defaultValues: { name: '거래량 돌파 전략', conditions: [{ field: 'volume_ratio', operator: 'gte', value: 1.5 }] } });
  const fields = useFieldArray({ control, name: 'conditions' });
  const save = useMutation({ mutationFn: (v: Form) => api.post('/strategies', v), onSuccess: () => qc.invalidateQueries({ queryKey: ['strategies'] }) });
  return <Page title="전략 연구소" subtitle="재현 가능한 조건을 저장하고 백테스트와 모의매매로 전달합니다">
    <Stack direction={{ xs: 'column', lg: 'row' }} gap={2}>
      <Card sx={{ flex: 1 }}><CardContent component="form" onSubmit={handleSubmit(v => save.mutate(v))}>
        <Typography fontWeight={800} mb={2}>새 전략</Typography>
        <TextField label="전략 이름" fullWidth {...register('name')} sx={{ mb: 2 }} />
        {fields.fields.map((f, i) => <Stack key={f.id} direction="row" gap={1} mb={1}>
          <TextField select label="지표" {...register(`conditions.${i}.field`)} sx={{ flex: 1 }}><MenuItem value="volume_ratio">거래량 배수</MenuItem><MenuItem value="rsi14">RSI14</MenuItem><MenuItem value="cross_up_ma5_ma20">MA5/20 상향돌파</MenuItem></TextField>
          <TextField select label="연산" {...register(`conditions.${i}.operator`)} sx={{ width: 100 }}><MenuItem value="gte">≥</MenuItem><MenuItem value="lte">≤</MenuItem><MenuItem value="eq">=</MenuItem></TextField>
          <TextField label="값" type="number" {...register(`conditions.${i}.value`, { valueAsNumber: true })} sx={{ width: 110 }} />
          <IconButton aria-label="조건 삭제" onClick={() => fields.remove(i)}><Delete /></IconButton>
        </Stack>)}
        <Stack direction="row" gap={1} mt={2}><Button startIcon={<Add />} onClick={() => fields.append({ field: 'rsi14', operator: 'gte', value: 45 })}>조건 추가</Button><Button type="submit" variant="contained">전략 저장</Button></Stack>
      </CardContent></Card>
      <Card sx={{ flex: 1 }}><CardContent><Typography fontWeight={800} mb={2}>저장된 전략</Typography>{list.data?.map(s => <Stack key={s.id} sx={{ p: 2, mb: 1, border: '1px solid', borderColor: 'divider', borderRadius: 2 }}><Typography fontWeight={700}>{s.name}</Typography><Typography variant="body2" color="text.secondary">{s.summary}</Typography></Stack>)}{!list.data?.length && <Typography color="text.secondary">저장된 전략이 없습니다.</Typography>}</CardContent></Card>
    </Stack>
  </Page>;
}
