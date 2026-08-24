// ==================================================
// GET HTML ELEMENTS
// ==================================================

const form =
    document.getElementById("summaryForm");

const loading =
    document.getElementById("loading");

const result =
    document.getElementById("result");

const error =
    document.getElementById("error");

const summary =
    document.getElementById("summary");

const keyPoints =
    document.getElementById("keyPoints");

const dropZone =
    document.getElementById("dropZone");

const fileInput =
    document.getElementById("file");

const fileName =
    document.getElementById("fileName");

const generateButton =
    document.querySelector(".generate-btn");

const newDocumentButton =
    document.getElementById("newDocumentBtn");


// ==================================================
// FILE PICKER
// ==================================================

fileInput.addEventListener(
    "change",
    function () {

        if (fileInput.files.length > 0) {

            fileName.innerText =
                fileInput.files[0].name;

            // Hide previous result
            result.classList.add(
                "hidden"
            );

            // Hide previous error
            error.classList.add(
                "hidden"
            );

        }

    }
);


// ==================================================
// DRAG OVER
// ==================================================

dropZone.addEventListener(
    "dragover",
    function (event) {

        event.preventDefault();

        dropZone.classList.add(
            "dragover"
        );

    }
);


// ==================================================
// DRAG LEAVE
// ==================================================

dropZone.addEventListener(
    "dragleave",
    function () {

        dropZone.classList.remove(
            "dragover"
        );

    }
);


// ==================================================
// DROP FILE
// ==================================================

dropZone.addEventListener(
    "drop",
    function (event) {

        event.preventDefault();

        dropZone.classList.remove(
            "dragover"
        );


        const files =
            event.dataTransfer.files;


        if (files.length > 0) {

            fileInput.files =
                files;

            fileName.innerText =
                files[0].name;


            // Hide previous result
            result.classList.add(
                "hidden"
            );


            // Hide previous error
            error.classList.add(
                "hidden"
            );

        }

    }
);


// ==================================================
// FORM SUBMISSION
// ==================================================

form.addEventListener(
    "submit",
    async function (event) {

        event.preventDefault();


        // ------------------------------------------
        // CHECK FILE
        // ------------------------------------------

        if (!fileInput.files.length) {

            error.innerText =
                "Please select a document first.";

            error.classList.remove(
                "hidden"
            );

            return;

        }


        // ------------------------------------------
        // HIDE OLD RESULT
        // ------------------------------------------

        result.classList.add(
            "hidden"
        );


        // ------------------------------------------
        // HIDE OLD ERROR
        // ------------------------------------------

        error.classList.add(
            "hidden"
        );


        // ------------------------------------------
        // SHOW LOADING
        // ------------------------------------------

        loading.classList.remove(
            "hidden"
        );


        // ------------------------------------------
        // DISABLE GENERATE BUTTON
        // ------------------------------------------

        generateButton.disabled =
            true;


        generateButton.innerHTML =
            `
            <span>⏳</span>
            Generating Summary...
            `;


        // ------------------------------------------
        // CREATE FORM DATA
        // ------------------------------------------

        const formData =
            new FormData(form);


        try {

            // --------------------------------------
            // SEND REQUEST TO FLASK
            // --------------------------------------

            const response =
                await fetch(
                    "/summarize",
                    {
                        method: "POST",
                        body: formData
                    }
                );


            // --------------------------------------
            // GET JSON RESPONSE
            // --------------------------------------

            const data =
                await response.json();


            // --------------------------------------
            // CHECK RESPONSE
            // --------------------------------------

            if (!response.ok) {

                throw new Error(
                    data.error ||
                    "Something went wrong."
                );

            }


            // --------------------------------------
            // GET GEMINI RESULT
            // --------------------------------------

            const text =
                data.result;


            // --------------------------------------
            // SEPARATE SUMMARY & KEY POINTS
            // --------------------------------------

            let summaryText =
                text;

            let pointsText =
                "";


            if (
                text.includes(
                    "KEY POINTS:"
                )
            ) {

                const parts =
                    text.split(
                        "KEY POINTS:"
                    );


                summaryText =
                    parts[0];


                pointsText =
                    parts[1];

            }


            // --------------------------------------
            // REMOVE "SUMMARY:"
            // --------------------------------------

            summaryText =
                summaryText
                    .replace(
                        "SUMMARY:",
                        ""
                    )
                    .trim();


            // --------------------------------------
            // DISPLAY SUMMARY
            // --------------------------------------

            summary.innerText =
                summaryText;


            // --------------------------------------
            // CLEAR OLD KEY POINTS
            // --------------------------------------

            keyPoints.innerHTML =
                "";


            // --------------------------------------
            // PROCESS KEY POINTS
            // --------------------------------------

            const points =
                pointsText
                    .split("\n")
                    .map(
                        function (point) {

                            return point
                                .replace(
                                    /^[-•*]\s*/,
                                    ""
                                )
                                .trim();

                        }
                    )
                    .filter(
                        function (point) {

                            return point !== "";

                        }
                    );


            // --------------------------------------
            // ADD KEY POINTS TO PAGE
            // --------------------------------------

            points.forEach(
                function (point) {

                    const paragraph =
                        document.createElement(
                            "p"
                        );


                    paragraph.innerText =
                        "• " + point;


                    keyPoints.appendChild(
                        paragraph
                    );

                }
            );


            // --------------------------------------
            // SHOW RESULT
            // --------------------------------------

            result.classList.remove(
                "hidden"
            );


            // --------------------------------------
            // SCROLL TO RESULT
            // --------------------------------------

            result.scrollIntoView({

                behavior:
                    "smooth",

                block:
                    "start"

            });

        }


        catch (err) {

            // --------------------------------------
            // SHOW ERROR
            // --------------------------------------

            error.innerText =
                err.message ||
                "Something went wrong.";


            error.classList.remove(
                "hidden"
            );


            error.scrollIntoView({

                behavior:
                    "smooth",

                block:
                    "center"

            });

        }


        finally {

            // --------------------------------------
            // HIDE LOADING
            // --------------------------------------

            loading.classList.add(
                "hidden"
            );


            // --------------------------------------
            // ENABLE BUTTON
            // --------------------------------------

            generateButton.disabled =
                false;


            // --------------------------------------
            // RESTORE BUTTON
            // --------------------------------------

            generateButton.innerHTML =
                `
                <span>✨</span>
                Generate Smart Summary
                <span class="arrow">→</span>
                `;

        }

    }
);


// ==================================================
// SUMMARIZE ANOTHER DOCUMENT
// ==================================================

newDocumentButton.addEventListener(
    "click",
    function () {


        // ------------------------------------------
        // CLEAR FILE
        // ------------------------------------------

        fileInput.value =
            "";


        // ------------------------------------------
        // RESET FILE NAME
        // ------------------------------------------

        fileName.innerText =
            "No file selected";


        // ------------------------------------------
        // HIDE RESULT
        // ------------------------------------------

        result.classList.add(
            "hidden"
        );


        // ------------------------------------------
        // HIDE ERROR
        // ------------------------------------------

        error.classList.add(
            "hidden"
        );


        // ------------------------------------------
        // SCROLL TO UPLOAD AREA
        // ------------------------------------------

        dropZone.scrollIntoView({

            behavior:
                "smooth",

            block:
                "center"

        });

    }
);