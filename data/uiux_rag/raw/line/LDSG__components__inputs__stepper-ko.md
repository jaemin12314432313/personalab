# Stepper

Stepper는 값을 증감시키는데 사용되는 컴포넌트입니다. 값을 감소시키는 마이너스 버튼과 추가하는 플러스 버튼을 제공합니다.

## Anatomy

- Left Button
- Text Field
- Right Button

## Element Patterns and Types

| Size | S (32) | M (46)
| State (Left) | Enabled | Disabled
| State (Right) | Enabled | Disabled

### Type

Container의 속성에 따라 Contained, Outlined 타입을 제공합니다.

### States

왼쪽, 오른쪽 버튼 및 전체를 각각 Disabled 상태로 사용할 수 있습니다.

### Size

Small, Medium 두 가지 사이즈를 제공합니다.

## Behavior

### Decrease and Increase Value

우측 플러스 버튼을 선택하여 값을 증가시키거나 좌측 마이너스 버튼을 선택하여 값을 증가시킵니다. 값이 최소값인 경우, 마이너스 버튼은 Disabled 됩니다.

증감의 폭은 옵션으로 선택할 수 있습니다.

Text Field 영역을 선택하여 직접 값을 입력할 수 있습니다.

## Usage

## Design Specs

### Resizing

|  | Element | Description
| 1 | Stepper Height | Fixed Margin
| 2 | Left Button Area | Fixed Margin
| 3 | Text Area | Adjustable Width
| 4 | Right Button Area | Fixed Margin

### Styles

|  | Element | Properties
| 1 | Left Icon | 
- Fill: Changeable

- Default

- Enabled: ldsg-color-black
- Disabled: ldsg-color-disabled-gray

- Size: Unchangeable

| 2 | Text Filed | 
- Typography: Changeable

- Default: ldsg-typography-title-s-100

- Color: Changeable

- Default

- Enabled: ldsg-color-black
- Disabled: ldsg-color-disabled-gray

| 3 | Right Icon | 
- Fill: Changeable

- Default

- Enabled: ldsg-color-black
- Disabled: ldsg-color-disabled-gray

- Size: Unchangeable