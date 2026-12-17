# Snackbar

Snackbar는 기본적으로 하단에 노출되는 타입을 사용하며 사용자 액션에 대한 일시적인 피드백을 제공합니다. 
기본적으로 전체 영역이 링크로 작동하며 별도 액션을 제공하는 것도 가능합니다.
팝업에 비해 주목도가 덜 필요한 피드백에서 사용합니다.

## Anatomy

- Container
- Left Item (Optional)
- Title (Optional)
- Description (Optional)
- Right Item (Optional)

## Element Patterns and Type

| Title | True (Default) | False |  |  |  | Title의 유무를 선택할 수 있습니다.
| Description | True (Default) | False |  |  |  | Description의 유무를 선택할 수 있습니다.
| Left Item | Avatar | Service | Icon | Slot | None (Default) | 원하는 타입을 선택할 수 있습니다.
| Right Item | Action Button (Default) | Arrow |  |  |  | 원하는 타입을 선택할 수 있습니다.

### Title

Title의 유무를 선택할 수 있습니다. Title이 있는 상태가 기본 값 (Default)입니다.

### Description

Description의 유무를 선택할 수 있습니다. Description이 있는 상태가 기본 값 (Default)입니다.

### Left Item

상황에 따라 5가지 타입을 사용할 수 있습니다. None 상태가 기본 값 (Default)입니다.

| Option Name | Description
| Avatar | 아바타는 사용자를 나타내는 컴포넌트로, 이미지 또는 사용자 이름의 텍스트를 사용할 수 있습니다.
자세한 내용은 Avatar를 참고해주세요.
| Service | 서비스 관련 이미지를 사용할 수 있습니다.
| Icon | 아이콘은 변경하여 사용가능하며, 선택에 따른 액션 또한 임의로 설정할 수 있습니다.
Icon은 LAICON 사용을 권장합니다. 자세한 내용은 Icongraphy를 참고해주세요.
| Slot | Slot은 제공되는 타입 이외의 다른 Image나 Graphic 요소 등을 활용하고자 할 때 사용합니다.
| None | Left Item을 사용하지 않습니다.

### Right Item

상황에 따라 3가지 타입을 사용할 수 있습니다. Action Button이 있는 상태가 기본 값 (Default)입니다.

| Option Name | Description
| Action Button | 사용자 액션을 확인하거나 실행합니다. 자세한 내용은 Action Button를 참고해주세요.
| Arrow | 자세히 보기 등 페이지 이동을 위한 버튼으로 사용합니다.
| None | Right Item을 사용하지 않습니다.

## Behavior

### Appear

사용자의 액션 이후 화면 하단에서 위로 올라옵니다.

### Disappear
Auto Disappear (Default)

사용자가 아무런 액션을 취하지 않은 경우, 4초 뒤에 사라집니다. 
사라지기 전 대기하는 시간을 4초~10초 사이에서 선택하여 변경할 수 있습니다.
Dismissed by User Action

사용자가 탭한 경우 바로 사라집니다.
탭 영역은 아래 Dismiss Touchable Area를 참고해주세요.
Dismiss Touchable Area

- 버튼이 있는 경우, 버튼 영역과 텍스트 영역 간의 마진을 제외한 부분이 터치 영역이 됩니다.
- 버튼이 없는 경우, 전체 영역이 터치 영역이 됩니다.

## Usage

- Text Area에는 사용자에게 전달하는 메시지를 포함할 수 있습니다.
- Title은 최대 1줄까지, Description은 최대 2줄까지 사용을 권장합니다.

- 메시지 내용과 관련있는 Left Item을 사용할 수 있지만 영역 자체가 별도의 기능이나 버튼으로 동작하지 않습니다.
- 메시지 영역을 활용하여 액션에 대한 가이드를 제공하고 Snackbar를 누르면 관련 화면으로 이동할 수 있습니다.
- Icon을 사용할 경우, 항목과 연관이 있는 아이콘을 사용하는 것을 권장합니다.

- 텍스트 버튼 또는 아이콘을 활용하여 우측에 액션 버튼을 제공할 수 있습니다.
- 별도 액션 버튼을 제공하지 않는 경우에는 Snackbar 전체 영역이 링크로 동작합니다.
단순한 피드백에 대한 정보만 제공하며, 선택하면 관련 화면으로 이동할 수 있습니다.

## Design Specs

### Placement

| Value | Description
| Bottom | Changeable

- Default: 16px

### Resizing

|  | Value | Description
| 1 | Flexible Width | 가로 값은 스크린 너비에 따라서 조정됩니다. (스크린 너비의 100%)
| 2 | Auto Height | 높이 값은 텍스트 줄 수에 따라 자동으로 조절됩니다.
| 3 | Fixed Padding | 고정 패딩 값으로 변경할 수 없습니다.
예시 1. 높이값은 Description 텍스트 길이에 따라 변경됩니다.

예시 2. 버튼 라벨의 길이에 따라 텍스트 영역이 변경됩니다.

예시 3. 스낵바 너비 사이즈에 따라 텍스트 영역 너비가 변경됩니다.

### Styles

|  | Element | Properties
| 1 | Container | 
- Background: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-opacity-black-85

| 2 | Left Item | 각 아이템의 규칙을 따릅니다.
| 3 | Title | 
- Typhography: Changeable

- Size: Unchangeable
- Color: Changeable

- Default: ldsg-color-white

| 4 | Description | 
- Typhography: Changeable

- Size: Unchangeable
- Color: Changeable

- Default: ldsg-opacity-white-40
- Only Description: ldsg-color-white

| 5 | Right Item | 각 아이템의 규칙을 따릅니다.
Options

| Element | Properties
| Avatar | 
- Size: Unchangeable

| Service | 
- Size: Unchangeable

| Icon | 
- Iconography: Changeable

- Contained: Unchangeable
- Outlined: Unchangeable

- Size: Unchangeable
- Color: Changeable

- Default: ldsg-color-gray-350

| Slot | 
- Size: Unchangeable

| Action Button | 
- Typography: Changeable

- Size: Unchangeable
- Color: Changeable

- Default: ldsg-color-brand-primary

| Arrow | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Changeable

- Default: ldsg-color-gray-350