# Tooltip

Tooltip은 요소의 부가정보를 제공하는 컴포넌트입니다. Large, Small 두 가지 사이즈가 있으며, 사이즈별로 컴포넌트 옵션이 다릅니다.

## Anatomy

- Container
- Tooltip Text
- Arrow (Optional)
- Close Button (Optional)
- Primary Action Button (Optional)
- Secondary Button (Optional)

## Element Patterns and Types

| Size | L | S
| Close Button | True | False
| Primary Action Button | True | False
| Secondary Button | True | False

### Size

Large, Small의 두 가지 사이즈를 제공합니다. Large 툴팁에서만 Primary, Secondary Button의 사용이 가능합니다. Large 툴팁은 너비를 원하는 데로 조절할 수 있습니다. Small 툴팁은 텍스트 길이에 따라 너비가 달라집니다.

### Close Button

우측 상단의 닫기 버튼의 제공 여부를 선택할 수 있습니다. Large 사이즈 툴팁의 경우, 버튼을 제거하면 텍스트 영역이 버튼 영역까지 확장됩니다. 닫기 버튼이 없는 경우, 화면 내에서 툴팁 외 다른 영역을 선택하면 툴팁이 닫힙니다.

### Primary Action Button

액션 버튼의 유무를 선택할 수 있습니다. 사용자에게 버튼 선택을 강조하지 않을 경우, 액션 버튼 없이 사용합니다.

### Secondary Button

Secondary Button은 툴팁의 정보에서 중요도가 낮지만 사용자에게 필요한 내용으로 이동할 수 있는 기능을 제공합니다. 강조할 액션이 있고 부가적으로 제공할 내용이 없는 경우 사용하지 않습니다.

## Behavior

### Interaction States

버튼 영역만 선택이 가능하며, Hover, Pressed 상태를 제공합니다.

### Appear

특정 트리거 (버튼, 아이콘 등)를 선택하면 해당 영역에 툴팁을 제공할 수 있습니다.

사용자 액션 없이 페이지 진입 시에 툴팁을 제공할 수 있습니다.

### Dismiss

Close Button이 있는 경우 버튼을 선택하여 툴팁을 제거할 수 있습니다.

Close Button이 없는 경우 화면 내 툴팁 외의 영역을 선택하여 제거할 수 있습니다.

## Usage

특정 기능의 설명이나 프로모션을 위한 정보를 제공할 때 사용할 수 있습니다.

Large 툴팁의 경우, 최소 마진 (좌/우 8)을 제외하고 전체 화면으로 너비를 늘려 사용할 수 있습니다.

Small 툴팁은 특정 요소의 정보를 간략하게 제공할 때 사용할 수 있습니다.

## Design Specs

### Placement

스크린의 시작/끝 지점과 최소 8px의 간격을 띄워서 사용해야 합니다. 툴팁이 설명하는 요소와 2~8px 간격을 두고 사용합니다.

Arrow는 상, 하, 좌, 우 Radius영역을 제외한 모든 부분에서 사용할 수 있습니다. Library에서 툴팁과 Arrow를 분리하여 제공합니다. 각 요소를 추가하여 그룹핑하여 사용합니다.

### Resizing

|  | Value | Description
| 1 | Padding | 고정 값으로 컴포넌트 크기 변경에도 유지됩니다.
| 2 | Margin Between Text and Button Area | 고정 값으로 컴포넌트 크기 변경에도 유지됩니다.
| 3 | Auto Height | 텍스트 길이, 버튼 영역의 유무에 따라 변경됩니다.
| 4 | Adjustable Width | 임의로 변경할 수 있습니다.
| 5 | Auto Width | 텍스트 길이에 따라 너비가 조정됩니다.
| 6 | Fixed Height | Small 툴팁은 고정 높이 값을 가지며 줄바꿈을 할 수 없습니다.
Example 1. Stretch The Width

너비를 조절할 수 있습니다. 조절한 너비에 따라 텍스트 줄 수가 달라집니다.
Example 2. Auto Height

텍스트의 길이가 길어짐에 따라 고정 값을 유지하고 높이가 늘어납니다. 길이의 제한은 없지만, 3줄 이하로 사용하는 것을 권장합니다.
