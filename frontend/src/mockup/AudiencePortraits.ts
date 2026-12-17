import type { Persona } from '../studio/model';

type AudiencePerson = { id:number; attributes:Persona['attributes'] };
const ageBands = [40, 50, 60, 70, 80];
const photosPerBand = 8;

export function audiencePortraits(people:readonly AudiencePerson[]) {
  const candidates = people.flatMap(({id,attributes:{profile}}) => {
    const {age,sex,job_group} = profile;
    if (job_group?.replace(/[\s·ㆍ]/g,'') !== '판매서비스' || !Number.isFinite(age) || age < 40 || age >= 90) {
      return [];
    }
    if (sex === '여' || sex === '여성') return [{id,age,sex:'female'}];
    if (sex === '남' || sex === '남성') return [{id,age,sex:'male'}];
    return [];
  }).sort((a,b) => a.id-b.id);
  const portraits = new Map<number,string>();
  const usedPhotos = new Set<string>();

  function assign(person:typeof candidates[number], bands:number[]) {
    for (const band of bands) {
      for (let offset=0; offset<photosPerBand; offset++) {
        const slot = (person.id+offset)%photosPerBand+1;
        const path = `/personas/portraits/sales-service/${person.sex}-${band}-${slot}.webp`;
        if (usedPhotos.has(path)) continue;
        portraits.set(person.id,path);
        usedPhotos.add(path);
        return;
      }
    }
  }

  // Reserve each decade's portraits for that group before borrowing from a neighboring decade.
  for (const person of candidates) assign(person,[Math.floor(person.age/10)*10]);
  for (const person of candidates) {
    if (portraits.has(person.id)) continue;
    const nearestBands = [...ageBands].sort((a,b) =>
      Math.abs(a+5-person.age)-Math.abs(b+5-person.age)
    );
    assign(person,nearestBands);
  }
  return portraits;
}
