# Radio Button

Radio Button은 사용자가 한 그룹에 있는 두 개 이상의 항목에서 하나의 항목만 선택할 수 있도록 합니다.

## Anatomy

- Container
- Text Label
- Description (Optional)

## Element Patterns and Types

| Description | True | False | 
| States | Enabled | Disabled | Error
| Selected | True | False | 

### Description

디스트립션의 유무를 선택할 수 있습니다. 디스크립션이 없는 상태가 기본 값 (Default)입니다.

### States

라디오 버튼은 일반 상태와 선택 상태의 두 종류의 상태를 가지며 각 상태는 Disabled 상태를 제외하고 중복하여 사용할 수 있습니다. Design Library에서는 Hover, Pressed 상태를 제공하지 않으며, 개발 시 자동으로 적용됩니다.
General States

| Enabled | 
- 컴포넌트가 사용 가능한 상태를 의미합니다.

| Disabled | 
- 컴포넌트를 사용할 수 없는 상태를 의미합니다.
- 해당 상태에서는 선택 상태 변경이 불가능합니다.

| Hover | 
- 마우스를 올린 경우 제공하는 상태로 PC Web에서만 제공합니다.
- Disable인 경우, 해당 상태를 사용할 수 없습니다.

| Pressed | 
- 클릭 중인 상태 (Mouse Down) 또는 탭 한 상태 (Touch Down)에서 제공됩니다.
- Disable인 경우, 해당 상태를 사용할 수 없습니다.

| Error | 
- 사용자가 선택사항을 누락했거나 잘못 선택한 경우의 오류가 있는 상태입니다. 선택 상태 변경이 가능합니다.

Select States

| Selected | 
- 체크박스가 체크된 상태를 의미합니다.

| Unselected | 
- 체크박스가 체크되지 않은 상태를 의미합니다.
- 기본 값 (Default)으로 제공됩니다.

## Behavior

기본 값 (Default)으로 아무것도 선택되지 않은 상태로 설정할 수 있으며, 항목 선택 후에는 전체를 Unselected 상태로 돌릴 수 없습니다.

그룹 내에서 한 가지 아이템을 선택할 수 있습니다.

## Usage