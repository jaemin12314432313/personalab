# Switch

Switch를 사용하여 On/Off 상태를 바로 변경할 수 있습니다.

## Anatomy

- Text Label
- Description Text (Optional)
- Container
- Thumb

## Element Patterns and Types

| Description | True | False | 
| States | Enabled | Disabled | Error
| On/Off | On | Off | 

### Description

디스크립션 텍스트의 유무를 선택할 수 있습니다. 디스크립션이 없는 상태가 기본 값 (Default)입니다.

### States On/Off

스위치는 일반 상태와 선택 상태의 두 종류의 상태를 가지며 각 상태는 Disabled 상태를 제외하고 중복하여 사용됩니다. Design Library에서는 Hover, Pressed 상태를 제공하지 않으며, 개발 시 자동으로 적용됩니다.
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

Select States

| On | 스위치가 켜져있는 상태를 의미합니다.
| Off | 스위치가 꺼져있는 상태를 의미합니다.

## Behavior

스위치를 끄거나 켰을 때, 연관된 요소에 바로 영향을 줍니다.