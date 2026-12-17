# Typography

LINE의 디자이너들이 웹 환경에서 검증된 Font-Family, Font-Weight, Letter-Spacing 등을 일관되게 디자인할 수 있는 타이포그래피 시스템을 제공합니다. 타이포그래피는 각각 고유 이름이 디자인 토큰으로 정의되어 있습니다. Title, Text의 2가지 타입이 있으며 사용 방법이 정의되어 있습니다. 4개의 언어가 서로 호환이 가능하도록 제작하여 Language Pack으로 제공합니다.

## Typography Token Name

타이포그래피 토큰 이름은 5가지 요소로 구성됩니다. Figma Library와 CSS Library에서 같은 요소의 이름을 사용하지만 다소 다른 부분이 있습니다. 자세한 내용은 아래 표를 참고해주세요.

|  | Category | Description
| 1 | Language | 
영문, 일본어, 번체 중국어, 태국어의 4개의 언어를 제공하며 각 언어의 표기 방식은 아래와 같습니다.

- 영어: EN
- 일본어: JP
- 번체 중국어: TC
- 태국어: TH

| 2 | Type | 
타이포그래피의 타입을 나타냅니다. Title, Text의 두 가지 타입이 있습니다.

| 3 | Size | 
타이포그래피 체계에서의 상대적인 사이즈를 나타내며 알파벳으로 표기합니다.
XS, S, M, L, XL, XXL을 사용합니다.

| 4 | Font Size | 
텍스트의 사이즈의 절댓값을 나타내며 숫자로 표기합니다.
디자인 파일 상에서 폰트 사이즈를 확인의 편의를 위한 표기로 CSS 토큰에서는 해당 표기를 사용하지 않습니다.

| 5 | Weight | 
텍스트의 굵기를 나타냅니다.
언어/폰트별로 굵기를 표기하는 방식이 달라 CSS 토큰에서는 100, 200, 300을 사용합니다.

## Usage

Title, Text 두 가지의 타입을 제공합니다. 타입별로 가독성을 확보하기 위한 Line-Height가 포함돼 있음으로 아래 표에 정의한 사용 목적 (Usage)에 맞춰 사용합니다.

- Title: H1~H6 등 헤드라인 및 리스트 타이틀, 서브 타이틀 등 타이틀에 사용되며 Line-Height 값이 작습니다.
- Text: Paragraph 등 본문, 버튼 레이블 등에 사용되며 가독성이 높은 Line-Height를 갖습니다.

| Type | Size | Token | Usage
| Title | XXL | ldsg-typography-title-xxl | Headings
|  | XL | ldsg-typography-title-xl | Headings
|  | L | ldsg-typography-title-l | Headings, List Item Title, Sub Title
|  | M | ldsg-typography-title-m | Headings, List Item Title, Sub Title
|  | S | ldsg-typography-title-s | Headings, List Item Title, Sub Title
|  | XS | ldsg-typography-title-xs | Headings, List Item Title, Sub Title
| Text | L | ldsg-typography-title-l | Body, Button Label
|  | M | ldsg-typography-text-m | Body, Button Label, Sub Text
Caption, Overline, Badge
|  | S | ldsg-typography-text-s | Body, Button Label, Sub Text
Caption, Overline, Badge
|  | XS | ldsg-typography-text-xs | Body, Button Label, Sub Text
Caption, Overline, Badge

## Language Pack

언어의 특성에 따라 같은 폰트 값을 가진 텍스트도 다른 가독성과 시각적 인상이 다릅니다. 같은 폰트 값을 가지고 디자인할 때 사용한 기준 언어와 다른 언어로 변환한 경우 가독성이 떨어지거나 디자인한 의도와 다르게 표현되는 문제가 발생합니다. 이를 해결하기 위해 LINE Design System for Global Family Service (LDSG) Language Pack을 제공합니다.

LDSG Language Pack은 영어, 일본어, 번체 중국어 및 태국어를 지원하며 언어별로 최적화된 타이포그래피를 제공합니다. LDSG 타이포그래피가 적용되어 있으면 쉽게 다른 언어로 변경하여 사용할 수 있어 다양한 국가에서 서비스되는 LINE Global Family Service간의 컴포넌트를 서로 호환하여 사용할 수 있도록 합니다.

### File Structure

LINE Design System for Global Family Service (LDSG) Library는 영어를 기본 언어로 사용합니다. Language Pack은 라이브러리 파일과 분리되어 있으며, 영어 외 언어로 디자인할 경우 Language Pack 파일을 라이브러리 파일과 링크하여 사용합니다.