# Overview

Foundation을 사용하여 디자인하게 되면 LINE Global Family Service 전반의 일관성을 향상시킬 수 있습니다. 또한, 개발자-디자이너의 공통 언어로 사용됩니다.

## Supporting Scope

8개 시각 요소를 Foundation으로 제공합니다. 카테고리별 페이지에서 자세한 내용을 다룹니다.

| Category | Visual Elements | Prefix
| Color | Colors | ldsg-color
| Typography | Typography | ldsg-font
|  | Line Height | ldsg-lineheight
| Layout | Breakpoint | ldsg-breakpoint
|  | Spacing | ldsg-spacing
| Object Style | Radius | ldsg-radius
|  | Border Width | ldsg-border
|  | Shadow | ldsg-shadow

## Design Token Names

디자인 토큰의 이름은 일정한 규칙을 가지고 있으며 이를 통해 특정 디자인 토큰의 속성을 유추할 수 있습니다.

| Category | Description
| Prefix | "LDSG" + Visual Atom 으로 구성되어 있습니다.
"LDSG"는 문구는 사용하는 디자인 시스템을 코드상에서 구분하기 위해 필수로 사용합니다.
Visual Element는 Color, Typography, Radius 등 시각 요소를 나타냅니다.
| Element Category | 시각 요소 하위의 카테고리를 나타내며 요소별로 다른 카테고리를 갖습니다.
컬러의 경우 Red, Green 등 색상 이름을 나타내며 타이포그래피의 경우 Headline, Subtitle 등의 타이포그래피 요소를 나타냅니다.
| Value | 값의 증감이나 변화를 나타내며 타이포그래피를 제외한 모든 요소는 100단위를 기준으로 사용합니다.
숫자가 높을수록 값이 증가합니다. 100은 가장 작은 단위이며 상황에 따라 50이 추가된 경우도 있습니다.
