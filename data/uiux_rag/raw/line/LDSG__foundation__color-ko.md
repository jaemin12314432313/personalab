# Color

LINE Global Family Service 고유의 브랜드 경험을 전달하면서 LINE Service 전반의 일관성을 유지하는 것을 돕습니다. 이를 위해 LINE Design System Rainbow Color를 기본으로 사용하면서 LINE Global Family Service에서 추가/변경하여 사용할 수 있는 Theme Color를 제공합니다.

## Rainbow Color

Rainbow Color는 LINE Design System for Global Family Service (LDSG) 컴포넌트의 바탕이 되는 컬러 시스템입니다. LDSG 컴포넌트는 이 컬러를 적극적으로 사용하여 제작되어 있습니다. 컬러 변경이 가능한 컴포넌트의 경우, Rainbow Color 범위 내에서 변경해야 합니다. 컬러 이름은 디자인 토큰과 매핑되어 있으며 개발팀과 커뮤니케이션 시, 해당 컬러 이름을 기준으로 커뮤니케이션합니다.

### Messenger Primary Palette

LINE Messenger에서 주요 색상으로 사용하는 컬러로 LINE Global Family Service에서도 해당 컬러를 위주로 사용합니다. LDSG 컴포넌트의 기본 (Default) 컬러로 사용되고 있지만, LINE Global Family Service 상황에 따라 다른 컬러로 변경하여 사용할 수 있습니다.
LINE Green (#06C755)

LINE Gray

LINE Black (#000000)

## Theme Color

LINE Global Family Service의 브랜드 관련 색상을 자유롭게 사용할 수 있는 Brand Color와 기능을 표현하는 Role Color를 제공합니다. Brand Color를 이용하여 디자인한 경우 주요 컴포넌트의 컬러 변경을 통해 테마 변경 (Theming)을 할 수 있습니다. Theme Colors는 LINE Global Family Service 브랜드 가이드라인에 따라 자유롭게 추가 및 변경이 가능합니다. 자세한 테마 구성 방법은 Theming 문서에서 다룹니다. (*Theming은 추후 지원 예정입니다.)

### Brand Color

LINE Green을 프라이머리 컬러로 사용하는 LINE Messenger 테마를 기본으로 합니다. LINE Global Family Service의 컬러에 따라 프라이머리 컬러를 재정의하여 사용할 수 있습니다. 또한, 제공되는 컬러 외에 추가하여 사용할 수 있습니다.

| Color Name | Design Token | Default Value (Variable)
| On Surface Color | 'ldsg-color-brand-onsurface' | 'ldsg-color-white'
| On Surface Color Alternative | 'ldsg-color-brand-onsurface-alt' | 'ldsg-color-black'
| Primary | 'ldsg-color-brand-primary' | 'ldsg-color-linegreen'
| Primary Alternative | 'ldsg-color-brand-primary-alt' | 'ldsg-color-lightgreen-700'
| Secondary | 'ldsg-color-brand-secondary' | 'ldsg-color-linenavy'
| Secondary Alternative | 'ldsg-color-brand-secondary-alt' | TBD

- Primary, Secondary: 서비스의 주요 색상으로 브랜드 이미지를 전달합니다.
- Primary, Secondary Alternative: Primary Secondary와 유사한 색상으로 지정하여 Primary, Secondary 컬러의 대체로 사용합니다.
- On Surface: Primary, Secondary 컬러 표면에 제공되는 컬러로 명암비 3:1 이상이 되도록 사용합니다.

### Role Color

특정한 목적이나 기능을 암시하는 컬러를 의미합니다. 기능별로 일관된 컬러를 제공하여 사용자가 쉽게 인지할 수 있게 하기 위한 목적으로 사용됩니다. 브랜드 색상과 유사하여 중복되는 경우에만 변경합니다.

| Theme Color Name | Design Token | Default Value (Variable)
| Positive | 'ldsg-color-role-positive' | 'ldsg-color-lime-600'
| Negative | 'ldsg-color-role-negative' | 'ldsg-color-red-600'
| Link | 'ldsg-color-role-link' | 'ldsg-color-blue-600'
| Primary Text | 'ldsg-color-role-primarytext' | 'ldsg-color-black'
| Disabled | 'ldsg-color-role-disabled' | #E4E4E4

- Positive: 긍정적인 피드백을 제공할 때 사용합니다. 주로 그린 계열 컬러를 사용합니다.
- Negative: 부정적인 피드백, 위험한 액션에 사용합니다. 주로 레드 계열 컬러를 사용합니다.
- Link: 링크 텍스트의 컬러로 사용합니다. 블루 계열의 컬러를 사용합니다.
- Primary Text: 일반 텍스트의 컬러로 사용합니다. 진한 그레이, 블랙을 사용합니다.
- Disabled (Content): 비활성화된 콘텐트의 컬러로 사용합니다. 비활성화된 버튼의 레이블 컬러로 사용할 수 있습니다.

## States

Hover, Pressed 등의 상태를 표현할 때, Opacity를 사용합니다. 투명도 사용으로 상태 표현에 문제가 있는 컴포넌트는 각 컴포넌트에서 예외로 기술합니다.

| Normal | Opacity: 100%
| Hover | Opacity: 70%
| Pressed | Opacity: 50%
| Disabled | 'ldsg-color-role-disabled'
