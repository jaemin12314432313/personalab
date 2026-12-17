# Bottom Sheet

Bottom Sheet는 화면 하단에 고정되어 기존 화면과 관련있는 내용이나 추가 설명 및 아이콘을 제공하기 위해 사용하는 컴포넌트입니다. 
또한, 사용자의 특정 액션에 중요도 높은 피드백을 주거나 사용자의 확인을 받는데도 사용할 수 있습니다. 
사용자는 Bottom Sheet를 통해 제공되는 설명이나 옵션, 확인에 집중할 수 있습니다.

## Anatomy

- Dimmer
- Header Area (Optional)
- Handlebar (Optional)
- Contents Area
- Button Area (Optional)

## Element Patterns and Types

| Element Pattern | Text, Avatar & Image List (Default) | Avatar | Grid | List | Image | Full Image | Custom | 7가지 타입을 선택할 수 있습니다.
| Dimmer | Modal (Default) | Interactive |  |  |  |  |  | 두 가지의 Modal과 Interactive 타입을 선택할 수 있습니다.
| Handlebar | True | False (Default) |  |  |  |  |  | Handlebar의 유/무를 선택할 수 있습니다.
| Header Area | Normal | Close Only (Default) | Tab Only | Search Only | None |  |  | 원하는 타입을 선택할 수 있습니다.
| Button Area | Vertical (Default) | Horizontal | Full Bleed | None |  |  |  | 원하는 타입을 선택할 수 있습니다.

### Element Pattern

요소의 패턴에 따라 7가지의 Bottom Sheet를 제공합니다.

| Element Pattern | Description
| Text | 기본 Bottom Sheet로 사용자의 확인이 필요한 경우 사용합니다.
| Avatar | 아바타 이미지가 있는 Bottom Sheet로 주로 OA 계정 추가 등에 사용합니다.
| Grid | 아이콘과 함께 제공되는 Bottom Sheet로 단일 선택이 필요한 경우 사용합니다.
| List | 텍스트 또는 아이콘과 함께 사용할 수 있는 목록으로 제공되는 Bottom Sheet로 단일 또는 중복 선택이 필요한 경우 사용합니다.
| Image | 2가지 비율의 이미지와 타이틀, 텍스트를 함께 사용할 수 있는 Bottom Sheet로 액션의 결과를 피드백하거나 확인을 받는데 사용합니다.
| Full Image | 버튼 영역 외 모든 영역을 이미지로 제공하는 Bottom Sheet로 주로 광고 이미지를 제공할 때 사용합니다.
| Custom | 상황에 따라 사용자가 직접 Bottom Sheet를 구성할 수 있습니다.

### General
Dimmer & Handle

- Dimmer의 여부에 따라 Modal과 Interactive 타입으로 나뉩니다.
- Handlebar는 배치된 위치를 기준으로 화면의 레이아웃을 조절할 때 사용합니다.
제공되는 Bottom Sheet의 모든 타입에서는 Handlebar의 유/무를 선택할 수 있습니다.

| Option Name | Description
| Modal | Bottom Sheet에서 액션을 완료하거나 취소하기 전까지는 기존 화면에서 다른 액션을 할 수 없습니다. 
Bottom Sheet의 뒤로 Dimmer의 사용이 필요합니다.
| Interactive | Modal과 달리 기존 화면과 상호작용할 수 있습니다. 
Bottom Sheet의 액션이 완료되지 않더라도 기존 화면을 확인할 수 있도록 Dimmer을 사용하지 않습니다.
Header AreaNormal (Top Navigation)

Header의 타이틀의 위치와 유/무를 선택할 수 있습니다.
Normal 타입에서는 기본적으로 Top Navigation을 포함하고 있습니다. 
또한, Contents Area를 제어할 수 있는 Search와 Tab의 옵션을 추가로 선택할 수 있습니다.
자세한 내용은 Top Navigation을 참고해주세요.
Close Only

Close Button과 Contents Area를 제어할 수 있는 Search와 Tab의 옵션을 추가로 선택할 수 있습니다. 
Close Button 사용은 Bottom Sheet 종료를 어렵게 만들기 때문에 사용에 유의해야합니다. Close Button의 컬러는 임의로 변경하여 사용할 수 있습니다.
Tab Only

Contents Area를 제어할 수 있는 Tab을 선택할 수 있습니다.
Search Only

Contents Area를 제어할 수 있는 Search를 선택할 수 있습니다.
Button Area

- Button Area에 세로형, 가로형 버튼을 선택하여 사용할 수 있습니다.
- 세로형 버튼의 주목도가 더 높으며 콘텐츠가 많은 경우 세로형 사용을 권장합니다.
- 간단한 Bottom Sheet인 경우 가로형 버튼 사용을 권장합니다.
- 제공되는 Button Area에서 Home Indicator 유/무를 선택할 수 있습니다.

| Option Name | Element Patterns | Description
| Vertical | Primary | 단순한 확인과 같은 한 가지의 액션만 있는 경우 사용합니다.
| Primary + Outlined | Secondary Action을 강조하기 위해 사용합니다.
| Primary + Ghost | 두 개의 버튼을 사용하는 경우 Primary 버튼을 더 강조하고 싶을 때 사용합니다.
| Primary + Secondary + Tertiary | 3개 버튼 사용은 권장하지 않습니다.
꼭 필요한 경우에만 사용을 고려해주세요.
| Horizontal | Contained Primary + Secondary | 두 가지 옵션이 있는 경우 사용합니다.
Primary 액션을 특별히 강조할 필요가 있는 경우 사용합니다.
| Ghost Primary + Secondary | 두 가지 옵션이 있는 경우 사용합니다.
Primary 액션을 특별히 강조할 필요가 없는 경우 사용합니다.

### Options
Text, Avatar & Image List

- 타이틀과 디스크립션은 두 가지 사이즈로 제공합니다.
기본 값은 Large이며 상황에 따라 Medium 사이즈를 사용합니다.
- 이미지, 텍스트 및 버튼과 같은 기본 요소 외에 Bottom Sheet에서 사용할 수 있는 추가 요소를 사용할 수 있습니다.
추가 요소를 사용하는 경우 각 요소의 동작 방식에 맞춰 작동합니다.

타이틀과 디스크립션의 위치를 선택할 수 있습니다.
Grid

그리드는 모듈과 확장형 두 가지 타입으로 제공합니다.
List

List에서는 다양한 옵션을 제공합니다. 자세한 내용은 Basic List를 참고해주세요.
Full Image

4가지의 이미지 비율을 제공하며 세로형 4:3, 1:1 은 Full Image Bottom Sheet에서만 사용할 수 있습니다. 
이미지는 라이브러리 파일에 포함된 가이드 라인을 벗어나지 않게 제작하는 것을 권장합니다.

| Pattern | Horizontal 16:9 | Horizontal 4:3 | 1:1 | Vertical 4:3
| Image Bottom Sheet | O | O | X | X
| Full Image Bottom Sheet | O | O | O | O
Custom

상황에 맞게 Slot을 변경하여 사용할 수 있습니다.

## Behavior

### Appear / Disappear

Close Button 혹은 Dimmer를 선택했을 때 모달이 닫힙니다.

### Expandable / Not Expandable
Expandable

Handlebar를 이용해 스크린을 확장할 수 있습니다.

- 기본 높이에서 Handlebar를 드래그하여 모달의 스크린을 확장할 수 있습니다.
콘텐츠에 따라 Full-height까지 확장할 수 있습니다.
- Bottom Sheet의 최상단을 넘어서까지 스크롤 또는 드래그할 경우, 스크린을 확장할 수 있습니다. (Optional)
- 스크롤이 0인 상태 (콘텐츠 최상단)에서 Handlebar를 아래로 드래그할 경우, 모달이 닫힙니다.
Not Expandable

스크린을 확장할 수 없는 Bottom Sheet는 Handlebar를 아래로 드래그하여 모달을 닫을 케이스와 그렇지 않은 케이스로 나뉘며, 콘텐츠에 따라 적절하게 적용합니다.

- 스크롤이 0인 상태 (콘텐츠 최상단)에서 Handlebar를 아래로 드래그할 경우, 모달이 닫힙니다.
- 콘텐츠에 따라 Handlebar를 아래로 드래그하여 모달을 닫는 것이 적합하지 않은 경우, Bottom Sheet를 고정하여 사용할 수 있습니다.

### With Keyboard
Non-Scrollable

Bottom Sheet 액션 중 키보드를 불러오는 경우, 키보드의 높이만큼 모달이 위쪽으로 이동합니다.
Scrollable

불러오는 Keyboard의 높이로 인해 모달 내에 컨텐츠를 표시할 수 없는 경우는 ‘Contents Area’에 스크롤을 생성하여 콘텐츠를 확인할 수 있게 합니다.
Expanded View

확장이 가능한 Bottom Sheet의 경우 키보드가 올라와 있는 상태에서 확장 시에도 키보드가 유지된 상태로 최대 높이까지 확장 할 수 있게 합니다.
최대 높이까지 확장된 상태에서 다시 원래 사이즈로 돌아오게 하는 것도 동일합니다.

### Scroll Area

콘텐츠가 최대 높이 또는 설정 높이 보다 길어지는 경우 상단 영역은 자동으로 스크롤영역이 됩니다.

Close Button은 스크롤되지 않습니다. 
사용하는 이미지의 특성을 고려하여 제공되는 다른 타입의 Close Button 옵션을 사용할 수 있습니다.

Navigation Bar 및 추가 옵션인 Tab, Search를 사용할 때에는 콘텐츠 영역만 자동으로 스크롤 영역이 됩니다.

추가 아이템별 스크롤 예시

## Usage

## Design Specs

### Resizing

|  | Element | Description
| 1 | Flexible Width | 
- 가로 값은 스크린 너비에 따라서 조정됩니다. (스크린 너비의 100%)

| 2 | Auto Height | 
- 콘텐츠 및 이미지 비율에 따라 변경되는 높이값으로 임의로 변경할 수 없습니다.
- Status bar 등 Safe Area를 제외한 0%~100% 사이에서 설정 가능합니다.
- Bottom Sheet가 디바이스 최대 높이를 초과하는 경우, 높이가 더 이상 늘어나지 않고 내부 스크롤이 발생합니다.

### Styles
General

|  | Element | Properties
| 1 | Container | 
- Width: Flexible Width, 100%
- Height: Auto
- Background Color: Changeable

- Default: ldsg-color-white

| 2 | Title | 
- Typhography: Changeable

- Size: Unchangeable
- Color: Changeable

- Default: ldsg-color-black

| 3 | Icon | 
- Iconography: Changeable

- Contained: Unchangeable
- Outlined: Unchangeable

- Size: Unchangeable
- Color: Changeable

- Default: ldsg-color-black

| 4 | Tab | 
- Tab의 규칙을 따릅니다.

| 5 | Search | 
- Search의 규칙을 따릅니다.(Link, TBD)

| 6 | Button Area | 
- Button의 규칙을 따릅니다.

### Options

|  | Element | Properties
| 1 | Image Area | 
- Background Fill: Changeable

- Default: None

- Provided Size

- 16:9 - W 375px, H 210px
- 4:3 - W 375px, H 281px
- 1:1 - W 375px, H 375px
- 3:4 - W 375px, H 500px

| 2 | Avatar | 
- Avatar의 규칙을 따릅니다.

| 3 | Title | Medium
- Typhography: Changeable

- Size: Unchangeable
- Color: Changeable

- Default: ldsg-color-black

Large (Default)
- Typhography: Changeable
- Size: Unchangeable
- Color: Changeable

- Default: ldsg-color-black

| 4 | Description | Medium (Default)
- Typhography: Changeable

- Size: Unchangeable
- Color: Changeable

- Default: ldsg-gray-500

Large (Default)
- Typhography: Changeable

- Size: Unchangeable
- Color: Changeable

- Default: ldsg-gray-500

Medium (Emphasized)
- Typhography: Changeable

- Size: Unchangeable
- Color: Changeable

- Default: $ldsg-gray-800

Large (Emphasized)
- Typhography: Changeable

- Size: Unchangeable
- Color: Changeable

- Default: ldsg-gray-800

| 5 | Link | 
- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- ldsg-color-role-link

| 6 | Page Indicator | 
- Page Indicator의 규칙을 따릅니다. (Link, TBD)

| 7 | List | 
- List의 규칙을 따릅니다.

| 8 | Gird Background | 
- Background Color: Changeable

- Default: ldsg-gray-150

| 9 | Grid Icon | 
- Iconography: Changeable

- Contained: Unchangeable
- Outlined: Unchangeable

- Size: Unchangeable
- Color: Changeable

- Default: ldsg-color-black

| 10 | Grid Text | 
- Typhography: Changeable

- Size: Unchangeable
- Color: Changeable

- Default: ldsg-color-black

### Landscape Mode

- 기본적으로 콘텐츠의 높이에 따라 전체 Bottom Sheet의 높이가 정해지며, 이는 가로모드에서도 동일합니다.
- 디바이스 너비가 다름으로 인해 콘텐츠의 높이가 달라지는 경우(기준 해상도 디바이스가 아닌 경우) Bottom Sheet의 높이가 달라질 수 있습니다.
- Bottom Sheet의 높이가 가로모드의 스크린 최대 높이를 초과하는 경우 가로모드로 전환했을 때 스크롤이 발생합니다.
이 때, 스크롤 시점을 ‘0’으로 보고 콘텐츠의 최상단부터 보여줍니다.