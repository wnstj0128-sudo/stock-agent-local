import { PropsWithChildren, ReactNode } from 'react';
import { Alert, Box, Button, Card, CardContent, Skeleton, Stack, Typography } from '@mui/material';
export function Page({title,subtitle,action,children}:PropsWithChildren<{title:string;subtitle:string;action?:ReactNode}>){return <><Stack direction={{xs:'column',sm:'row'}} justifyContent="space-between" gap={2} mb={3}><Box><Typography variant="h4" fontWeight={850}>{title}</Typography><Typography color="text.secondary" mt={.5}>{subtitle}</Typography></Box>{action}</Stack>{children}</>}
export function Metric({label,value,detail,tone='normal'}:{label:string;value:string|number;detail?:string;tone?:'normal'|'good'|'bad'}){return <Card><CardContent><Typography variant="caption" color="text.secondary" fontWeight={700}>{label}</Typography><Typography variant="h5" fontWeight={800} mt={1} color={tone==='good'?'success.main':tone==='bad'?'error.main':'text.primary'}>{value}</Typography>{detail&&<Typography variant="caption" color="text.secondary">{detail}</Typography>}</CardContent></Card>}
export function Loading(){return <Stack spacing={2}><Skeleton height={90}/><Skeleton height={300}/></Stack>}
export function ErrorState({onRetry}:{onRetry?:()=>void}){return <Alert severity="error" action={onRetry&&<Button onClick={onRetry}>재시도</Button>}>백엔드 API에 연결할 수 없습니다. 로컬 서버가 127.0.0.1:8100에서 실행 중인지 확인하세요.</Alert>}

