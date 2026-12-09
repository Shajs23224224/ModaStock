import { describe, expect, it } from 'vitest'
import { countAdjustment, dateBoundary, makePending } from './inventoryLogic'

describe('Inventory and physical count',()=>{
  it('turns a physical count into an adjustment with an optimistic balance guard',()=>{
    expect(countAdjustment('v',10,7,'Conteo')).toEqual({variant_id:'v',movement_type:'ADJUSTMENT',quantity:3,adjustment_direction:'DECREASE',expected_stock:10,reason:'Conteo'})
    expect(countAdjustment('v',3,9,'Conteo')?.adjustment_direction).toBe('INCREASE')
    expect(countAdjustment('v',3,3,'Conteo')).toBeNull()
  })
  it('rejects invalid counts and missing justifications',()=>{
    expect(()=>countAdjustment('v',2,1.1,'Conteo')).toThrow()
    expect(()=>countAdjustment('v',2,-1,'Conteo')).toThrow()
    expect(()=>countAdjustment('v',2,1,'  ')).toThrow()
  })
  it('retains an exact operation and idempotency key for repeated transmission',()=>{
    const data=countAdjustment('v',2,1,'Conteo')!
    const pending=makePending(data)
    expect(JSON.parse(JSON.stringify(pending))).toEqual(pending)
    expect(pending.key.length).toBeGreaterThan(20)
    expect(makePending(data).key).not.toBe(pending.key)
  })
  it('creates an inclusive calendar-date filter via the next local midnight',()=>{
    expect(new Date(dateBoundary('2026-12-09')).getDate()).toBe(9)
    expect(new Date(dateBoundary('2026-12-09',true)).getDate()).toBe(10)
    expect(dateBoundary('')).toBe('')
  })
})
