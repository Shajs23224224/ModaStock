import type { MovementWrite } from './api'

export type PendingMovement = { key: string; data: MovementWrite }
export const MAX_STOCK = 2147483647

export function countAdjustment(variantId: string, before: number, counted: number, reason: string): MovementWrite | null {
  if (![before,counted].every(n => Number.isInteger(n) && n >= 0 && n <= MAX_STOCK))
    throw new Error('Ingresa cantidades enteras válidas.')
  if (!reason.trim()) throw new Error('El motivo es obligatorio.')
  const difference = counted - before
  if (!difference) return null
  return {variant_id:variantId,movement_type:'ADJUSTMENT',quantity:Math.abs(difference),
    adjustment_direction:difference>0?'INCREASE':'DECREASE',expected_stock:before,reason:reason.trim()}
}

export function makePending(data: MovementWrite): PendingMovement {
  return {key:crypto.randomUUID(), data}
}

export function dateBoundary(date: string, nextDay=false) {
  if (!date) return ''
  const value = new Date(date+'T00:00:00')
  if (nextDay) value.setDate(value.getDate()+1)
  return value.toISOString()
}
