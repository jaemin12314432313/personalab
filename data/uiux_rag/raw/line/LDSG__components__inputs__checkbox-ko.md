# Checkbox

Checkbox는 선택을 위한 입력 요소로 사용자가 다중 항목을 선택하는데 사용됩니다.

## Anatomy

- Container
- Text Label
- Description text (Optional)

## Element Patterns and Types

| Description | True | False | 
| States | Enabled | Disabled | Error
| Selected | Selected | Unselected | Indeterminate

### Description

디스트립션의 유무를 선택할 수 있습니다. 디스크립션이 없는 상태가 기본 값 (Default)입니다.

### States

체크박스는 일반 상태와 선택 상태의 두 종류의 상태를 가지며 각 상태는 Disabled 상태를 제외하고 중복하여 사용할 수 있습니다. Design Library에서는 Hover, Pressed 상태를 제공하지 않으며, 개발 시 자동으로 적용됩니다.

### General States

| Disabled | 
- 컴포넌트를 사용할 수 없는 상태를 의미합니다.
- 해당 상태에서는 선택 상태 변경이 불가능합니다.

| Hover | 
- 마우스를 올린 경우 제공하는 상태로 PC Web에서만 제공합니다.
- Disable인 경우, 해당 상태를 사용할 수 없습니다.

| Pressed | 
- 클릭 중인 상태 (Mouse Down) 또는 탭 한 상태 (Touch Down)에서 제공됩니다.
- Disable 인 경우, 해당 상태를 사용할 수 없습니다.

| Error | 
- 사용자가 선택사항을 누락했거나 잘못 선택한 경우의 오류가 있는 상태입니다. 선택 상태 변경이 가능합니다.

| Enabled | 
- 컴포넌트가 사용 가능한 상태를 의미합니다.

### Select States

| Selected | 
- 체크박스가 체크된 상태를 의미합니다.

| Unselected | 
- 체크박스가 체크되지 않은 상태를 의미합니다.
- 기본 값 (Default)으로 제공됩니다.

| Indeterminate | 
- 체크박스 하위에 여러 그룹의 항목이 선택된 경우, 하위 항목들의 선택 상태가 다른 경우 제공합니다.

## Behavior

### Nesting

부모 컴포넌트로써 자식 컴포넌트를 하위에 추가할 수 있습니다. 부모 체크박스가 선택되거나 해제된 경우, 자식 체크박스 전체의 상태가 부모 체크박스와 동일하게 변경됩니다.

자식 체크박스의 상태가 섞여 있는 경우, 부모 체크박스의 상태는 Indeterminate상태로 제공됩니다. Indeterminate 상태의 체크박스를 선택하면, 하위의 자식 체크박스는 모두 Selected 상태로 변경됩니다.

## Usage

### Single Item

선택됨, 선택되지 않음의 두 가지 상태 중 하나 (Mutually Exclusive)를 선택할 때 사용할 수 있습니다.