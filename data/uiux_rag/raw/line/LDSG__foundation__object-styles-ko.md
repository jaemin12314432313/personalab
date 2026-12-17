# Object Styles

UI 전반의 시각적 일관성을 유지하기 위한 Radius, Border Width, Shadow의 3가지 시각 요소를 Object Styles로 분류하여 제공합니다. 버튼, 텍스트 인풋 등의 디자인 컴포넌트 컨테이너에 적용되는 스타일 속성을 의미합니다.

## Radius

시각적으로 편안한 인상을 주기 위해 대부분의 컴포넌트에 Radius를 사용합니다. 적용되어 있는 Radius 값은 컴포넌트별로 특별한 정의가 없는 경우, LINE Design System for Global Family Service (LDSG) Foundation 범위에서 변경하여 사용할 수 있습니다.

LDSG Radius는 3px, 5px, 7px, 12px, 50%의 5가지 Radius값을 Foundation으로 제공합니다.

| Design Token | Value | Description
| ldsg-radius-100 | 3px | 가장 작은 값으로 주로 배지 등 작은 컴포넌트에 사용됩니다.
| ldsg-radius-200 | 5px | 가장 자주 사용되는 값으로 주로 버튼 등의 중간 사이즈 컴포넌트에 사용됩니다.
| ldsg-radius-300 | 7px | 주로 카드 등의 페이지 50% 컴포넌트에서 사용됩니다.
| ldsg-radius-400 | 12px | 주로 Modal Sheet, Popup 등의 화면의 50% 이상 크기를 가진 컴포넌트에 사용됩니다.
| ldsg-radius-circle | 50% | 컴포넌트 높이 또는 너비 값의 50%로 사용 시, 원형이 됩니다.

## Border Width

0.5px, 1px, 2px의 3가지 Border Width를 제공합니다. Border 50 (0.5px)은 일부 데스크탑 웹 또는 디바이스에서 표시되지 않을 수 있어 작은 오브젝트에 한하여 사용하며 사용 시 주의가 필요합니다.

| Design Token | Value | Usage
| ldsg-border-50 | 0.5px | 0.5px Border Width는 예외적인 경우에만 사용합니다.
일부 디바이스에서 적절하게 표시되지 않을 수 있어 사용에 주의가 필요합니다.
| ldsg-border-100 | 1px | 기본 값으로 가장 일반적으로 사용합니다.
| ldsg-border-200 | 2px | 요소의 대비가 강하게 필요한 경우 사용합니다.

## Shadow

옅은 회색 배경용 3가지, 흰색 배경용 3가지의 6가지 쉐도우를 제공합니다. 배경에 따라 쉐도우 값이 최적화 되어 있어 배경에 맞춰 사용하는 것을 권장합니다.

### On White

|  | Category | Design Token | Value | Usage
| 1 | Shadow 100 | ldsg-shadow-on-white-100 | 0px 0px 2px rgba (0, 0, 0, 0.07),
0px 1px 2px rgba (0, 0, 0, 0.07); | 
가장 작은 쉐도우로 흰색 배경 위의 작은 오브젝트에 사용합니다.

e.g. Small Button, Chips, Badge

| 2 | Shadow 200 | ldsg-shadow-on-white-200 | 0px 1px 6px rgba (0, 0, 0, 0.12); | 
중간 사이즈의 쉐도우로 흰색 배경위의 중간 사이즈 오브젝트에 사용합니다.

e.g. Mid/Large Button

| 3 | Shadow 300 | ldsg-shadow-on-white-300 | 0px 1px 20px rgba (0, 0, 0, 0.07); | 
큰 사이즈의 쉐도우로 흰색 배경의 화면 너비 50%를 초과하는 큰 오브젝트에 사용하거나 강조가 필요한 컴포넌트에 사용합니다.

e.g. Large Card, Bottom Sheet

### On Light Gray

|  | Category | Design Token | Value | Usage
| 1 | Shadow 100 | ldsg-shadow-on-gray-100 | 0px 0px 1px rgba (0, 0, 0, 0.05),
0px 1px 1px rgba (0, 0, 0, 0.05); | 
가장 작은 쉐도우로 회색 배경 위의 작은 오브젝트에 사용합니다.

e.g. Small Button, Chips, Badge

| 2 | Shadow 200 | ldsg-shadow-on-gray-200 | 0px 1px 4px rgba (0, 0, 0, 0.06); | 
중간 사이즈의 쉐도우로 회색 배경위의 중간 사이즈 오브젝트에 사용합니다.

e.g. Mid/Large Button

| 3 | Shadow 300 | ldsg-shadow-on-gray-300 | 0px 1px 15px rgba (0, 0, 0, 0.04); | 
큰 사이즈의 쉐도우로 회색 배경의 화면 너비 50%를 초과하는 큰 오브젝트에 사용하거나 강조가 필요한 컴포넌트에 사용합니다.

e.g. Large Card, Bottom Sheet