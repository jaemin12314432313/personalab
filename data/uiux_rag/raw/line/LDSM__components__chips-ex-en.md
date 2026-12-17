# Chips

Chips are components that briefly display an attribute or action.

## Anatomy

#### 1. Container area

Composed of a plane (filled) or a contour (stroke) as a background area that contains chip elements.
The container width can be determined based on the label area.

#### 2. Image area (Optional)

is an area where a profile or thumbnail can be displayed.

#### 3. Label area

The chip content is displayed as text, and an auxiliary icon, etc. can be selectively displayed together.

## Types

The Component Type is classified according to the usability of chips.

- Action type is used for the purpose of executing or setting up actions related to the content.
- The Filter type is used for the purpose of filtering the content.
- The Choice type is used for the purpose of selecting one of the options related to the content. Default selection values are normally provided, and exposed by applying the contour color to the selected option.

## State

|  | Action | Filter | Choice | Description
| Deselected |  |  |  | Default state of not being selected
A deselected state
| Selected | The action occurs when tapped. |  |  | A state of being selected by tapping

## Usage

### Filter type - General

Use by displaying an attribute or action briefly. Content filtering is possible.

### Filter type - Multi

- Both single selections and multiple selections can be used.
- The sub-items of the chip may be changed to dynamic depending on the chip selected by the user.

### Choice type

Use by listing the options that can be selected by users as chip components in the currently set option.

### Action type

Use dynamically based on the context of the content.

## Placement

### General

- List the chips from left to right.
- You can place to enable line break or swipe.
- Place on the next line if the width of the next chip is longer than the margin remaining on the screen when placing a line break.
- When placing a swipe function, place so it can be recognized as a swipeable area.
