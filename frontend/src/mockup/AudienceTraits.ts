export type TraitValue = string | number;
export type TraitScale = {
  key: string;
  label: string;
  description: string;
  values: readonly TraitValue[];
  captions?: readonly string[];
};

const relativeGrades = ['낮음', '중간', '높음'];
export const audienceTraits: readonly TraitScale[] = [
  { key: 'learning_ease', label: '학습 용이성', description: '새 서비스에 쉽게 익숙해지는 정도', values: relativeGrades },
  { key: 'information_verification', label: '정보 검증 성향', description: '정보의 사실과 근거를 확인하는 정도', values: relativeGrades },
  { key: 'online_transaction_familiarity', label: '온라인 거래 익숙함', description: '온라인 쇼핑·결제·은행·예약에 익숙한 정도', values: relativeGrades },
  { key: 'privacy_concern', label: '개인정보 우려', description: '개인정보가 걱정되는 정도', values: [1, 2, 3, 4, 5] },
  { key: 'generative_ai_familiarity', label: '생성형 AI 친숙도', description: '생성형 AI를 알고 사용해 본 정도', values: ['모름', '들어봄', '앎', '이용'], captions: ['몰라요', '들어봤어요', '알고 있어요', '써봤어요'] },
  { key: 'digital_skills', label: '디지털 활용 능력', description: '스마트기기로 필요한 일을 해내는 정도', values: ['낮음', '중간', '충분'] },
  { key: 'help_availability', label: '도움 가용성', description: '막혔을 때 도움을 받을 수 있는 정도', values: relativeGrades },
  { key: 'novelty', label: '새것 선호', description: '신제품과 새 기능을 받아들이는 정도', values: relativeGrades },
];

export function traitValueLabel(scale: TraitScale, value: TraitValue) {
  return scale.captions?.[scale.values.indexOf(value)] ?? (typeof value === 'number' ? `${value}점` : value);
}
