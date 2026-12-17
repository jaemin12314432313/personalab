# 사용자 인증

앱인토스에서 사용자를 식별하고 인증하는 방법을 안내해요. 토스 인증, 토스 로그인, 사용자 식별키를 연동할 때 필요한 흐름과 마이그레이션 가이드를 확인할 수 있어요.

* [토스 인증](https://developers-apps-in-toss.toss.im/guide/authentication/contract.md)
* [토스 로그인](https://developers-apps-in-toss.toss.im/guide/authentication/intro.md)
* [토스 로그인 마이그레이션](https://developers-apps-in-toss.toss.im/guide/authentication/migration.md)
* [사용자 식별키 발급](https://developers-apps-in-toss.toss.im/guide/authentication/anon-key.md)
* [유저 정보 불러오기](https://developers-apps-in-toss.toss.im/guide/authentication/user-info.md)
* [사용자 식별키 인증 코드 발급](https://developers-apps-in-toss.toss.im/guide/authentication/anonymous-key-auth-code.md)


---

# Agent Instructions
This documentation is published with GitBook. GitBook is the documentation platform designed so that both humans and AI agents can read, navigate, and reason over technical content effectively. Learn more at gitbook.com.

## Querying This Documentation
If you need additional information that is not directly available in this page, you can query the documentation by asking a question.

Perform an HTTP GET request on the following URL with the `ask` and `goal` query parameters:

```
GET https://developers-apps-in-toss.toss.im/guide/authentication.md?ask=<question>&goal=<user_goal>
```

`ask` is the immediate question: it should be specific, self-contained, and written in natural language.
`goal` is what the user is ultimately trying to achieve, the reason they need the answer. Sharing it helps GitBook give you a better, more relevant answer. A goal is most helpful when it describes the outcome the user wants rather than restating the question. For example, with `ask=how do I create an API token`, a goal like `automate deployments from our CI pipeline` lets GitBook tailor the answer to that use case.

The response will contain a direct answer to the question and relevant excerpts and sources from the documentation.

Use this mechanism when the answer is not explicitly present in the current page, you need clarification or additional context, or you want to retrieve related documentation sections.
