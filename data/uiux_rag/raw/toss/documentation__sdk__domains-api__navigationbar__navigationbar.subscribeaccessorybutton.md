# NavigationBar.subscribeAccessoryButton

### 기능 설명

[NavigationBar.addAccessoryButton](https://developers-apps-in-toss.toss.im/documentation/sdk/domains-api/navigationbar/navigationbar.addaccessorybutton.md)으로 추가한 액세서리 버튼의 클릭을 구독해요. 버튼을 클릭하면 `onEvent` 콜백을 실행해요. 호출하면 구독을 해제하는 함수를 반환해요. 페이지를 벗어날 때 구독을 해제해 주세요.

### 타입

**Params**

```ts
type SubscribeAccessoryButtonEventParams = {
  onEvent: () => void;
  onError?: (error: Error) => void;
};
```

* `onEvent`: 버튼을 클릭했을 때 실행하는 콜백이에요.
* `onError`: 이벤트 구독 중 오류가 발생했을 때 실행하는 콜백이에요. 생략할 수 있어요.

**Response**

구독을 해제하는 함수 `() => void`를 반환해요. 버튼을 제거하려면 [NavigationBar.removeAccessoryButton](https://developers-apps-in-toss.toss.im/documentation/sdk/domains-api/navigationbar/navigationbar.removeaccessorybutton.md)을 호출해요.

### 예시 코드

```js
import { NavigationBar } from "@apps-in-toss/web-framework";

const unsubscribe = NavigationBar.subscribeAccessoryButton({
  onEvent: () => {
    console.log("찜하기 버튼을 클릭했어요.");
  },
  onError: (error) => {
    console.error(error);
  },
});

await NavigationBar.addAccessoryButton({
  accessibilityLabel: "찜하기",
  icon: { name: "icon-heart-mono" },
});

// 페이지를 벗어날 때 구독을 해제해요.
unsubscribe();
```


---

# Agent Instructions
This documentation is published with GitBook. GitBook is the documentation platform designed so that both humans and AI agents can read, navigate, and reason over technical content effectively. Learn more at gitbook.com.

## Querying This Documentation
If you need additional information that is not directly available in this page, you can query the documentation by asking a question.

Perform an HTTP GET request on the following URL with the `ask` and `goal` query parameters:

```
GET https://developers-apps-in-toss.toss.im/documentation/sdk/domains-api/navigationbar/navigationbar.subscribeaccessorybutton.md?ask=<question>&goal=<user_goal>
```

`ask` is the immediate question: it should be specific, self-contained, and written in natural language.
`goal` is what the user is ultimately trying to achieve, the reason they need the answer. Sharing it helps GitBook give you a better, more relevant answer. A goal is most helpful when it describes the outcome the user wants rather than restating the question. For example, with `ask=how do I create an API token`, a goal like `automate deployments from our CI pipeline` lets GitBook tailor the answer to that use case.

The response will contain a direct answer to the question and relevant excerpts and sources from the documentation.

Use this mechanism when the answer is not explicitly present in the current page, you need clarification or additional context, or you want to retrieve related documentation sections.
