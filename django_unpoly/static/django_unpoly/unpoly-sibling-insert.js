"use strict";

// Optional extension: insert a server-rendered fragment after an existing element.
up.on("up:fragment:loaded", function (event) {
    const response = event.response;
    if (!response) return;

    const anchorSelector = response.header("X-Up-Insert-Sibling-After");
    const sourceSelector = response.header("X-Up-Insert-Sibling-Source");
    if (!anchorSelector || !sourceSelector) return;

    const parsed = new DOMParser().parseFromString(response.text, "text/html");
    let anchor, source;
    try {
        anchor = document.querySelector(anchorSelector);
        source = parsed.querySelector(sourceSelector);
    } catch (error) {
        if (error.name !== "SyntaxError") throw error;
        return;
    }
    if (!anchor || !source) return;

    const element = document.importNode(source, true);
    if (anchor.insertAdjacentElement("afterend", element)) {
        up.hello(element);
    }
});
