
const API_BASE = "";

// ==========================================
// APPLICATION STATE
// ==========================================

let currentPage = 1;
const pageSize = 10;

let totalPages = 1;
let allWorkflows = [];

let currentReportId = null;
let currentApprovalWorkflowId = null;


 
// ==========================================
// WORKFLOW DELETION STATE
// ==========================================

let deletionWorkflows = [];
let selectedWorkflowIds = new Set();
let deletionInProgress = false;

// ==========================================
// DOM ELEMENTS
// ==========================================

const tableContainer = document.getElementById("workflowTableContainer");
const searchInput = document.getElementById("searchInput");
const statusFilter = document.getElementById("statusFilter");
const sortSelect = document.getElementById("sortSelect");

const reportsContainer = document.getElementById("reportsContainer");
const refreshReportsButton = document.getElementById("refreshReportsButton");

const reportModalElement = document.getElementById("reportModal");
const reportModal = reportModalElement
    ? new bootstrap.Modal(reportModalElement)
    : null;

const approvalModalElement = document.getElementById("approvalModal");
const approvalModal = approvalModalElement
    ? new bootstrap.Modal(approvalModalElement)
    : null;


// ==========================================
// HELPER FUNCTIONS
// ==========================================

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[character]);
}


function formatDate(dateValue) {
    if (!dateValue) return "Not available";

    const date = new Date(dateValue);

    if (Number.isNaN(date.getTime())) {
        return "Not available";
    }

    return date.toLocaleString();
}


async function getResponseData(response) {
    const responseText = await response.text();

    let data = {};

    try {
        data = responseText ? JSON.parse(responseText) : {};
    } catch {
        data = { detail: responseText };
    }

    if (!response.ok) {
        throw new Error(
            data.detail ||
            data.message ||
            `Request failed with status ${response.status}`
        );
    }

    return data;
}


// ==========================================
// WORKFLOW MANAGEMENT
// ==========================================

async function fetchWorkflows() {
    const sortValue = sortSelect?.value || "created_at:desc";
    const statusValue = statusFilter?.value || "";

    const sortOptions = {
        newest: {
            sort_by: "created_at",
            sort_order: "desc"
        },
        oldest: {
            sort_by: "created_at",
            sort_order: "asc"
        },
        recently_updated: {
            sort_by: "updated_at",
            sort_order: "desc"
        },
        highest_id: {
            sort_by: "id",
            sort_order: "desc"
        },
        lowest_id: {
            sort_by: "id",
            sort_order: "asc"
        },
        "created_at:desc": {
            sort_by: "created_at",
            sort_order: "desc"
        },
        "created_at:asc": {
            sort_by: "created_at",
            sort_order: "asc"
        },
        "updated_at:desc": {
            sort_by: "updated_at",
            sort_order: "desc"
        },
        "id:desc": {
            sort_by: "id",
            sort_order: "desc"
        },
        "id:asc": {
            sort_by: "id",
            sort_order: "asc"
        }
    };

    const sorting = sortOptions[sortValue] || sortOptions.newest;

    const params = new URLSearchParams({
        page: currentPage,
        page_size: pageSize,
        sort_by: sorting.sort_by,
        sort_order: sorting.sort_order
    });

    if (statusValue) {
        params.append("status", statusValue);
    }

    try {
        const response = await fetch(
            `${API_BASE}/workflows/?${params.toString()}`
        );

        const data = await getResponseData(response);

        allWorkflows = data.workflows || [];
        totalPages = data.total_pages || 1;

        renderWorkflows();
        updatePagination(data);

    } catch (error) {
        console.error("Workflow loading error:", error);

        if (tableContainer) {
            tableContainer.innerHTML = `
                <div class="empty-state">
                    <p>Unable to load workflows.</p>
                    <small>${escapeHTML(error.message)}</small>
                </div>
            `;
        }
    }
}


// ==========================================
// RENDER WORKFLOWS
// ==========================================

function renderWorkflows() {
    if (!tableContainer) return;

    const searchTerm = searchInput?.value
        .trim()
        .toLowerCase() || "";

    const filteredWorkflows = allWorkflows.filter(workflow => {
        const objective = (workflow.objective || "").toLowerCase();
        return objective.includes(searchTerm);
    });

    if (filteredWorkflows.length === 0) {
        tableContainer.innerHTML = `
            <div class="empty-state">
                <p>No workflows found.</p>
                <small>Try changing your search or filters.</small>
            </div>
        `;

        const workflowCount = document.getElementById("workflowCount");

        if (workflowCount) {
            workflowCount.textContent = "0 workflows";
        }

        return;
    }

    tableContainer.innerHTML = `
        <div class="table-responsive">
            <table class="table align-middle">
                <thead>
                    <tr>
                        <th>ID</th>
                        <th>Business objective</th>
                        <th>Status</th>
                        <th>Last updated</th>
                        <th>Action</th>
                    </tr>
                </thead>

                <tbody>
                    ${filteredWorkflows.map(workflow => `
                        <tr>
                            <td>#${escapeHTML(workflow.id)}</td>

                            <td>
                                <div class="workflow-objective">
                                    ${escapeHTML(workflow.objective)}
                                </div>
                            </td>

                            <td>
                                <span class="status-badge status-${escapeHTML(
                                    workflow.status || "pending"
                                )}">
                                    ${escapeHTML(workflow.status || "pending")}
                                </span>
                            </td>

                            <td>
                                ${escapeHTML(
                                    formatDate(
                                        workflow.updated_at ||
                                        workflow.created_at
                                    )
                                )}
                            </td>

                            <td>
                                <div class="d-flex gap-2 flex-wrap">

                                    <button
                                        type="button"
                                        class="secondary-button"
                                        data-details-action="open"
                                        data-workflow-id="${escapeHTML(workflow.id)}">
                                        <i class="bi bi-info-circle"></i>
                                        Details
                                    </button>

                                    <button
                                        type="button"
                                        class="secondary-button"
                                        data-execution-action="history"
                                        data-workflow-id="${escapeHTML(workflow.id)}">
                                        <i class="bi bi-clock-history"></i>
                                        History
                                    </button>

                                    ${workflow.status === "pending_approval" ? `
                                        <button
                                            type="button"
                                            class="primary-button"
                                            data-approval-action="review"
                                            data-workflow-id="${escapeHTML(workflow.id)}">
                                            <i class="bi bi-clipboard-check"></i>
                                            Review
                                        </button>
                                    ` : ""}
                                </div>
                            </td>
                        </tr>
                    `).join("")}
                </tbody>
            </table>
        </div>
    `;

    const workflowCount = document.getElementById("workflowCount");

    if (workflowCount) {
        workflowCount.textContent =
            `${filteredWorkflows.length} workflows`;
    }
}


// ==========================================
// PAGINATION
// ==========================================

function updatePagination(data = {}) {
    const previousButton = document.getElementById("previousPage");
    const nextButton = document.getElementById("nextPage");
    const pageNumber = document.getElementById("pageNumber");

    currentPage = data.page || currentPage;
    totalPages = data.total_pages || 1;

    if (pageNumber) {
        pageNumber.textContent = `${currentPage} / ${totalPages}`;
    }

    if (previousButton) {
        previousButton.disabled = currentPage <= 1;
    }

    if (nextButton) {
        nextButton.disabled = currentPage >= totalPages;
    }
}


// ==========================================
// DASHBOARD STATISTICS
// ==========================================

async function loadStatistics() {
    const statistics = [
        {
            id: "totalWorkflows",
            status: ""
        },
        {
            id: "completedWorkflows",
            status: "completed"
        },
        {
            id: "pendingWorkflows",
            status: "pending"
        },
        {
            id: "failedWorkflows",
            status: "failed"
        },
        {
            id: "approvalWorkflows",
            status: "pending_approval"
        }
    ];

    await Promise.all(statistics.map(async item => {
        try {
            const params = new URLSearchParams({
                page: 1,
                page_size: 1,
                sort_by: "created_at",
                sort_order: "desc"
            });

            if (item.status) {
                params.append("status", item.status);
            }

            const response = await fetch(
                `${API_BASE}/workflows/?${params.toString()}`
            );

            const data = await getResponseData(response);

            const element = document.getElementById(item.id);

            if (element) {
                element.textContent = data.total_workflows ?? 0;
            }

        } catch (error) {
            console.error(`Statistics error (${item.id}):`, error);
        }
    }));
}


// ==========================================
// MANAGEMENT APPROVAL
// ==========================================

async function openApprovalReview(workflowId) {
    if (!approvalModal) {
        alert("Approval modal was not found in the dashboard.");
        return;
    }

    currentApprovalWorkflowId = workflowId;

    const objectiveElement = document.getElementById("approvalObjective");
    const summaryElement = document.getElementById("approvalSummary");
    const recommendationsElement = document.getElementById(
        "approvalRecommendations"
    );
    const feedbackElement = document.getElementById("approvalFeedback");
    const messageElement = document.getElementById("approvalMessage");

    if (objectiveElement) {
        objectiveElement.textContent = "Loading...";
    }

    if (summaryElement) {
        summaryElement.textContent = "Loading...";
    }

    if (recommendationsElement) {
        recommendationsElement.textContent = "Loading recommendations...";
    }

    if (feedbackElement) {
        feedbackElement.value = "";
    }

    if (messageElement) {
        messageElement.textContent = "";
        messageElement.className = "mb-3";
    }

    approvalModal.show();

    try {
        const workflowResponse = await fetch(
            `${API_BASE}/workflows/${workflowId}`
        );

        const workflow = await getResponseData(workflowResponse);

        if (workflow.status !== "pending_approval") {
            throw new Error("This workflow is no longer awaiting approval.");
        }

        const executionResponse = await fetch(
            `${API_BASE}/workflows/${workflowId}/executions`
        );

        const executionData = await getResponseData(executionResponse);

        const approvalExecution = (executionData.executions || [])
            .filter(execution =>
                execution.agent_name === "Approval"
            )
            .pop();

        if (!approvalExecution) {
            throw new Error("Approval request could not be found.");
        }

        const approvalRequest = approvalExecution.output_data || {};
        const recommendations =
            approvalRequest.recommendations || [];

        if (objectiveElement) {
            objectiveElement.textContent =
                approvalRequest.objective || workflow.objective || "Not available";
        }

        if (summaryElement) {
            summaryElement.textContent =
                approvalRequest.strategic_summary || "No summary available.";
        }

        if (recommendationsElement) {
            if (!recommendations.length) {
                recommendationsElement.innerHTML = `
                    <p class="text-muted">
                        No recommendations were provided.
                    </p>
                `;
            } else {
                recommendationsElement.innerHTML = recommendations.map(
                    (item, index) => `
                        <div class="border rounded p-3 mb-3">
                            <div class="d-flex flex-wrap justify-content-between gap-2">
                                <h6 class="mb-1">
                                    ${index + 1}. ${escapeHTML(item.issue)}
                                </h6>

                                <span class="badge ${
                                    item.priority === "high"
                                        ? "bg-danger"
                                        : item.priority === "medium"
                                            ? "bg-warning text-dark"
                                            : "bg-secondary"
                                }">
                                    ${escapeHTML(item.priority || "Unspecified")} priority
                                </span>
                            </div>

                            <p class="small text-muted mb-2">
                                Frequency: ${escapeHTML(item.frequency ?? "N/A")}
                                &nbsp;|&nbsp;
                                Percentage: ${escapeHTML(item.percentage ?? "N/A")}%
                            </p>

                            <strong class="small">Recommended actions</strong>

                            <ul class="mt-2 mb-0">
                                ${(item.recommended_actions || []).map(action => `
                                    <li>${escapeHTML(action)}</li>
                                `).join("")}
                            </ul>
                        </div>
                    `
                ).join("");
            }
        }

    } catch (error) {
        console.error("Approval review error:", error);

        if (recommendationsElement) {
            recommendationsElement.textContent = error.message;
        }
    }
}


function setApprovalButtonsLoading(isLoading) {
    const approveButton = document.getElementById("approveWorkflowButton");
    const rejectButton = document.getElementById("rejectWorkflowButton");

    if (approveButton) {
        approveButton.disabled = isLoading;
        approveButton.textContent = isLoading
            ? "Processing..."
            : "Approve Recommendations";
    }

    if (rejectButton) {
        rejectButton.disabled = isLoading;
        rejectButton.textContent = isLoading
            ? "Processing..."
            : "Reject";
    }
}


async function submitApprovalDecision(approved) {
    if (!currentApprovalWorkflowId) {
        alert("No workflow selected for approval.");
        return;
    }

    const feedbackElement = document.getElementById("approvalFeedback");
    const messageElement = document.getElementById("approvalMessage");

    const feedback = feedbackElement?.value.trim() || "";

    if (!approved && !feedback) {
        if (messageElement) {
            messageElement.textContent =
                "Please provide feedback explaining why the recommendations are rejected.";

            messageElement.className = "alert alert-warning mb-3";
        }

        return;
    }

    setApprovalButtonsLoading(true);

    if (messageElement) {
        messageElement.textContent = "Submitting management decision...";
        messageElement.className = "alert alert-info mb-3";
    }

    try {
        const response = await fetch(
            `${API_BASE}/workflows/${currentApprovalWorkflowId}/approval`,
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    approved: approved,
                    feedback: feedback
                })
            }
        );

        const result = await getResponseData(response);

        if (messageElement) {
            messageElement.textContent = result.message;
            messageElement.className = "alert alert-success mb-3";
        }

        await refreshDashboard();

        setTimeout(() => {
            approvalModal?.hide();
        }, 1200);

    } catch (error) {
        console.error("Approval submission error:", error);

        if (messageElement) {
            messageElement.textContent = error.message;
            messageElement.className = "alert alert-danger mb-3";
        }

    } finally {
        setApprovalButtonsLoading(false);
    }
}


// ==========================================
// WORKFLOW DETAILS
// ==========================================

async function openWorkflowDetails(workflowId) {

    let detailsModalElement = document.getElementById(
        "workflowDetailsModal"
    );

    if (!detailsModalElement) {

        document.body.insertAdjacentHTML("beforeend", `
            <div
                class="modal fade"
                id="workflowDetailsModal"
                tabindex="-1"
                aria-hidden="true"
            >
                <div class="modal-dialog modal-xl modal-dialog-centered modal-dialog-scrollable">
                    <div class="modal-content custom-modal">

                        <div class="modal-header">
                            <div>
                                <h5 class="modal-title">
                                    <i class="bi bi-info-circle me-2"></i>
                                    Workflow Details
                                </h5>
                                <small id="detailsWorkflowLabel"></small>
                            </div>

                            <button
                                type="button"
                                class="btn-close"
                                data-bs-dismiss="modal"
                                aria-label="Close">
                            </button>
                        </div>

                        <div
                            class="modal-body"
                            id="workflowDetailsContent">
                            Loading workflow details...
                        </div>

                        <div class="modal-footer">
                            <button
                                type="button"
                                class="secondary-button"
                                data-bs-dismiss="modal">
                                Close
                            </button>
                        </div>

                    </div>
                </div>
            </div>
        `);

        detailsModalElement = document.getElementById(
            "workflowDetailsModal"
        );
    }

    const detailsModal = bootstrap.Modal.getOrCreateInstance(
        detailsModalElement
    );

    const content = document.getElementById(
        "workflowDetailsContent"
    );

    const label = document.getElementById(
        "detailsWorkflowLabel"
    );

    label.textContent = `Workflow #${workflowId}`;

    content.innerHTML = `
        <div class="text-center p-4">
            <div class="spinner-border" role="status"></div>
            <p class="mt-3">Loading complete workflow information...</p>
        </div>
    `;

    detailsModal.show();

    const displayValue = value => {
        if (value === null || value === undefined || value === "") {
            return "Not available";
        }

        if (typeof value === "object") {
            return JSON.stringify(value, null, 2);
        }

        return String(value);
    };

    const getArray = data => {
        if (Array.isArray(data)) return data;
        if (Array.isArray(data?.executions)) return data.executions;
        if (Array.isArray(data?.reports)) return data.reports;
        if (Array.isArray(data?.items)) return data.items;
        return [];
    };

    const formatOutput = value => {
        if (value === null || value === undefined) {
            return "No output recorded.";
        }

        if (typeof value === "string") {
            try {
                return JSON.stringify(JSON.parse(value), null, 2);
            } catch {
                return value;
            }
        }

        return JSON.stringify(value, null, 2);
    };

    const findAgent = (executions, agentName) => {
        return [...executions].reverse().find(execution =>
            (execution.agent_name || "")
                .toLowerCase()
                .includes(agentName.toLowerCase())
        );
    };

    const getAgentOutput = execution => {
        if (!execution) return null;

        let output = execution.output_data ??
                     execution.action_output ??
                     execution.output ??
                     null;

        if (typeof output === "string") {
            try {
                output = JSON.parse(output);
            } catch {
                return output;
            }
        }

        return output;
    };

    const createSection = (title, icon, body) => `
        <div class="border rounded p-3 mb-4">
            <h6 class="mb-3">
                <i class="bi ${icon} me-2"></i>
                ${title}
            </h6>
            ${body}
        </div>
    `;

    const createJSON = value => `
        <pre class="p-3 rounded"
             style="white-space: pre-wrap; overflow-wrap: anywhere;">${escapeHTML(
                 formatOutput(value)
             )}</pre>
    `;

    try {

        const [workflowResponse, executionResponse, reportResponse] =
            await Promise.all([
                fetch(`${API_BASE}/workflows/${workflowId}`),
                fetch(`${API_BASE}/workflows/${workflowId}/executions`),
                fetch(`${API_BASE}/workflows/${workflowId}/reports`)
            ]);

        const workflow = await getResponseData(workflowResponse);

        let executions = [];
        let reports = [];

        if (executionResponse.ok) {
            const executionData = await getResponseData(executionResponse);
            executions = getArray(executionData);
        }

        if (reportResponse.ok) {
            const reportData = await getResponseData(reportResponse);
            reports = getArray(reportData);
        }

        const analyst = findAgent(executions, "Analyst");
        const strategy = findAgent(executions, "Strategy");
        const verification = findAgent(executions, "Verification");
        const approval = findAgent(executions, "Approval");

        const analysisOutput = getAgentOutput(analyst);
        const strategyOutput = getAgentOutput(strategy);
        const verificationOutput = getAgentOutput(verification);
        const approvalOutput = getAgentOutput(approval);

        const generalFields = [
            ["Workflow ID", workflow.id],
            ["Objective", workflow.objective],
            ["Status", workflow.status],
            ["Created At", formatDate(workflow.created_at)],
            ["Last Updated", formatDate(workflow.updated_at)]
        ];

        const generalHTML = createSection(
            "General Information",
            "bi-clipboard-data",
            generalFields.map(([heading, value]) => `
                <div class="mb-3">
                    <strong>${escapeHTML(heading)}</strong>
                    <p class="mb-0 mt-1">
                        ${escapeHTML(displayValue(value))}
                    </p>
                </div>
            `).join("")
        );

        // APPROVAL DETAILS

        const approvalDecision =
            approvalOutput?.approved ??
            approvalOutput?.approval_status ??
            approvalOutput?.status ??
            workflow.approval_status;

        const approvalFeedback =
            approvalOutput?.feedback ??
            approvalOutput?.approval_feedback ??
            workflow.approval_feedback;

        const approvalHTML = createSection(
            "Approval Details",
            "bi-person-check",
            `
                <p>
                    <strong>Decision:</strong>

                    <span class="status-badge status-${
                        approvalDecision === false ||
                        approvalDecision === "rejected"
                            ? "rejected"
                            : approvalDecision === true ||
                              approvalDecision === "approved"
                                ? "completed"
                                : "pending"
                    }">
                        ${
                            approvalDecision === false ||
                            approvalDecision === "rejected"
                                ? "Rejected"
                                : approvalDecision === true ||
                                  approvalDecision === "approved"
                                    ? "Approved"
                                    : "Not available"
                        }
                    </span>
                </p>

                <p>
                    <strong>Management Feedback:</strong>
                </p>

                <p>
                    ${escapeHTML(displayValue(approvalFeedback))}
                </p>
            `
        );

        const analysisHTML = createSection(
            "Analysis Summary",
            "bi-bar-chart-line",
            analysisOutput
                ? createJSON(analysisOutput)
                : `<p class="text-muted mb-0">
                    Analysis results are not available in the execution records.
                   </p>`
        );

        const recommendationsHTML = createSection(
            "Business Recommendations",
            "bi-lightbulb",
            strategyOutput
                ? createJSON(strategyOutput)
                : `<p class="text-muted mb-0">
                    Recommendations are not available in the execution records.
                   </p>`
        );

        const verificationHTML = createSection(
            "Verification Results",
            "bi-shield-check",
            verificationOutput
                ? createJSON(verificationOutput)
                : `<p class="text-muted mb-0">
                    Verification results are not available in the execution records.
                   </p>`
        );

        const reportGenerated = reports.length > 0;

        const reportHTML = createSection(
            "Executive Report",
            "bi-file-earmark-text",
            `
                <p>
                    <strong>Report Generated:</strong>

                    <span class="status-badge status-${
                        reportGenerated ? "completed" : "pending"
                    }">
                        ${reportGenerated ? "Yes" : "No"}
                    </span>
                </p>

                <p class="mb-0">
                    <strong>Stored Reports:</strong>
                    ${reports.length}
                </p>
            `
        );

        content.innerHTML = `
            ${generalHTML}
            ${approvalHTML}
            ${analysisHTML}
            ${recommendationsHTML}
            ${verificationHTML}
            ${reportHTML}
        `;

    } catch (error) {

        console.error("Workflow details error:", error);

        content.innerHTML = `
            <div class="alert alert-danger">
                <strong>Unable to load workflow details.</strong>
                <p class="mb-0 mt-2">
                    ${escapeHTML(error.message)}
                </p>
            </div>
        `;
    }
}


// ==========================================
// AGENT EXECUTION HISTORY
// ==========================================

async function openExecutionHistory(workflowId) {

    let historyModalElement = document.getElementById(
        "executionHistoryModal"
    );

    if (!historyModalElement) {

        document.body.insertAdjacentHTML("beforeend", `
            <div
                class="modal fade"
                id="executionHistoryModal"
                tabindex="-1"
                aria-hidden="true"
            >
                <div class="modal-dialog modal-xl modal-dialog-centered modal-dialog-scrollable">

                    <div class="modal-content custom-modal">

                        <div class="modal-header">
                            <div>
                                <h5 class="modal-title">
                                    <i class="bi bi-clock-history me-2"></i>
                                    Agent Execution History
                                </h5>

                                <small id="historyWorkflowLabel"></small>
                            </div>

                            <button
                                type="button"
                                class="btn-close"
                                data-bs-dismiss="modal"
                                aria-label="Close">
                            </button>
                        </div>

                        <div
                            class="modal-body"
                            id="executionHistoryContent">
                            Loading execution history...
                        </div>

                        <div class="modal-footer">
                            <button
                                type="button"
                                class="secondary-button"
                                data-bs-dismiss="modal">
                                Close
                            </button>
                        </div>

                    </div>
                </div>
            </div>
        `);

        historyModalElement = document.getElementById(
            "executionHistoryModal"
        );
    }

    const historyModal = bootstrap.Modal.getOrCreateInstance(
        historyModalElement
    );

    const content = document.getElementById(
        "executionHistoryContent"
    );

    const label = document.getElementById(
        "historyWorkflowLabel"
    );

    label.textContent = `Workflow #${workflowId}`;

    content.innerHTML = `
        <div class="text-center p-4">
            <div class="spinner-border" role="status"></div>
            <p class="mt-3">Loading agent executions...</p>
        </div>
    `;

    historyModal.show();

    try {

        const [workflowResponse, executionResponse] =
            await Promise.all([
                fetch(`${API_BASE}/workflows/${workflowId}`),
                fetch(`${API_BASE}/workflows/${workflowId}/executions`)
            ]);

        const workflow = await getResponseData(workflowResponse);
        const executionData = await getResponseData(executionResponse);

        const executions = Array.isArray(executionData)
            ? executionData
            : executionData.executions || [];

        const workflowHTML = `
            <div class="border rounded p-3 mb-4">
                <h6 class="mb-3">
                    <i class="bi bi-clipboard-data me-2"></i>
                    Workflow Information
                </h6>

                <p>
                    <strong>Objective:</strong><br>
                    ${escapeHTML(workflow.objective)}
                </p>

                <p class="mb-0">
                    <strong>Status:</strong>
                    ${escapeHTML(workflow.status)}
                </p>
            </div>
        `;

        if (executions.length === 0) {
            content.innerHTML = workflowHTML + `
                <div class="empty-state">
                    <p>No agent executions found.</p>
                </div>
            `;
            return;
        }

        const executionHTML = executions.map(execution => {

            const agentName = execution.agent_name || "Unknown Agent";
            const status = execution.status || "unknown";

            const inputData =
                execution.input_data ??
                execution.action_input ??
                {};

            const outputData =
                execution.output_data ??
                execution.action_output ??
                {};

            const executionId = execution.id ?? "N/A";

            const createdAt = execution.created_at
                ? formatDate(execution.created_at)
                : "Not available";

            return `
                <div class="border rounded p-3 mb-3">

                    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">

                        <h6 class="mb-0">
                            <i class="bi bi-cpu me-2"></i>
                            ${escapeHTML(agentName)}
                        </h6>

                        <span class="status-badge">
                            ${escapeHTML(status)}
                        </span>

                    </div>

                    <div class="small text-muted mb-3">
                        Execution #${escapeHTML(executionId)}
                        &nbsp;·&nbsp;
                        ${escapeHTML(createdAt)}
                    </div>

                    <details class="mb-3">
                        <summary class="fw-semibold">
                            <i class="bi bi-box-arrow-in-right me-2"></i>
                            Input Data
                        </summary>

                        <pre class="p-3 rounded mt-2"
                             style="white-space: pre-wrap; overflow-wrap: anywhere;">${escapeHTML(
                                 typeof inputData === "string"
                                     ? inputData
                                     : JSON.stringify(inputData, null, 2)
                             )}</pre>
                    </details>

                    <details>
                        <summary class="fw-semibold">
                            <i class="bi bi-box-arrow-right me-2"></i>
                            Output Data
                        </summary>

                        <pre class="p-3 rounded mt-2"
                             style="white-space: pre-wrap; overflow-wrap: anywhere;">${escapeHTML(
                                 typeof outputData === "string"
                                     ? outputData
                                     : JSON.stringify(outputData, null, 2)
                             )}</pre>
                    </details>

                </div>
            `;

        }).join("");

        content.innerHTML = `
            ${workflowHTML}

            <div class="mb-3">
                <h6>
                    <i class="bi bi-diagram-3 me-2"></i>
                    Agent Execution Records
                </h6>

                <p class="text-muted small">
                    Total executions: ${executions.length}
                </p>
            </div>

            ${executionHTML}
        `;

    } catch (error) {

        console.error("Execution history error:", error);

        content.innerHTML = `
            <div class="alert alert-danger">
                <strong>Unable to load execution history.</strong>
                <p class="mb-0 mt-2">
                    ${escapeHTML(error.message)}
                </p>
            </div>
        `;
    }
}


// ==========================================
// REPORT CENTER
// ==========================================

async function getAllWorkflowsForReports() {
    const firstParams = new URLSearchParams({
        page: 1,
        page_size: 100,
        sort_by: "id",
        sort_order: "desc"
    });

    const firstResponse = await fetch(
        `${API_BASE}/workflows/?${firstParams.toString()}`
    );

    const firstData = await getResponseData(firstResponse);

    let workflows = firstData.workflows || [];

    const totalPagesAvailable = firstData.total_pages || 1;

    for (let page = 2; page <= totalPagesAvailable; page++) {

        const params = new URLSearchParams({
            page,
            page_size: 100,
            sort_by: "id",
            sort_order: "desc"
        });

        const response = await fetch(
            `${API_BASE}/workflows/?${params.toString()}`
        );

        const data = await getResponseData(response);

        workflows = workflows.concat(data.workflows || []);
    }

    return workflows;
}


async function loadReports() {
    if (!reportsContainer) return;

    reportsContainer.innerHTML = `
        <div class="loading-state">
            Loading reports...
        </div>
    `;

    try {

        const workflows = await getAllWorkflowsForReports();

        if (workflows.length === 0) {
            reportsContainer.innerHTML = `
                <div class="empty-state">
                    <p>No reports available yet.</p>
                    <small>Run a workflow to generate your first report.</small>
                </div>
            `;
            return;
        }

        const reportResponses = await Promise.all(
            workflows.map(async workflow => {

                try {
                    const response = await fetch(
                        `${API_BASE}/workflows/${workflow.id}/reports`
                    );

                    const data = await getResponseData(response);

                    return data.reports || [];

                } catch (error) {

                    console.error(
                        `Could not load reports for workflow ${workflow.id}:`,
                        error
                    );

                    return [];
                }
            })
        );

        const reports = reportResponses.flat();

        reports.sort((a, b) => {
            return new Date(b.created_at || 0) -
                   new Date(a.created_at || 0);
        });

        renderReports(reports);

    } catch (error) {

        console.error("Report loading error:", error);

        reportsContainer.innerHTML = `
            <div class="empty-state">
                <p>Unable to load reports.</p>
                <small>${escapeHTML(error.message)}</small>
            </div>
        `;
    }
}


function renderReports(reports) {
    if (!reportsContainer) return;

    if (!reports.length) {
        reportsContainer.innerHTML = `
            <div class="empty-state">
                <p>No reports available yet.</p>
                <small>Complete a workflow to generate a report.</small>
            </div>
        `;
        return;
    }

    reportsContainer.innerHTML = `
        <div class="report-list">

            ${reports.map(report => `
                <div class="report-item"
                     style="
                        display: flex;
                        flex-wrap: wrap;
                        align-items: center;
                        justify-content: space-between;
                        gap: 16px;
                        padding: 20px;
                        margin-bottom: 14px;
                        border: 1px solid var(--border);
                        border-radius: 16px;
                        background: rgba(10, 20, 13, 0.55);
                     ">

                    <div style="flex: 1; min-width: 200px;">

                        <h5 style="margin-bottom: 8px;">
                            <i class="bi bi-file-earmark-bar-graph"></i>
                            ${escapeHTML(report.title)}
                        </h5>

                        <small style="color: var(--muted);">
                            Report #${escapeHTML(report.id)}
                            &nbsp;·&nbsp;
                            Workflow #${escapeHTML(report.workflow_id)}
                            &nbsp;·&nbsp;
                            ${escapeHTML(formatDate(report.created_at))}
                        </small>

                    </div>

                    <div class="report-actions"
                         style="display: flex; flex-wrap: wrap; gap: 8px;">

                        <button
                            type="button"
                            class="secondary-button"
                            data-report-action="open"
                            data-report-id="${escapeHTML(report.id)}">
                            <i class="bi bi-eye"></i>
                            Open
                        </button>

                        <button
                            type="button"
                            class="secondary-button"
                            data-report-action="markdown"
                            data-report-id="${escapeHTML(report.id)}">
                            <i class="bi bi-file-earmark-text"></i>
                            MD
                        </button>

                        <button
                            type="button"
                            class="primary-button"
                            data-report-action="pdf"
                            data-report-id="${escapeHTML(report.id)}">
                            <i class="bi bi-file-pdf"></i>
                            PDF
                        </button>

                    </div>
                </div>
            `).join("")}

        </div>
    `;
}


// ==========================================
// OPEN REPORT PREVIEW
// ==========================================

async function openReport(reportId) {

    try {

        const response = await fetch(
            `${API_BASE}/reports/${reportId}`
        );

        const report = await getResponseData(response);

        currentReportId = report.id;

        const modalTitle = document.getElementById("reportModalTitle");
        const reportPreview = document.getElementById("reportPreview");

        if (modalTitle) {
            modalTitle.textContent = report.title || "Business Report";
        }

        if (reportPreview) {
            reportPreview.textContent =
                report.content || "This report has no content.";
        }

        if (reportModal) {
            reportModal.show();
        }

    } catch (error) {

        console.error("Could not open report:", error);

        alert(`Unable to open report: ${error.message}`);
    }
}


// ==========================================
// DOWNLOAD REPORTS
// ==========================================

function downloadReport(reportId, format) {

    if (!reportId) {
        alert("Report ID is missing.");
        return;
    }

    let downloadURL;

    if (format === "pdf") {

        downloadURL = `${API_BASE}/reports/${reportId}/download/pdf`;

    } else if (format === "markdown") {

        downloadURL = `${API_BASE}/reports/${reportId}/download`;

    } else {

        return;
    }

    window.location.href = downloadURL;
}


// ==========================================
// WORKFLOW CREATION AND EXECUTION
// ==========================================

function showFormMessage(message, type = "info") {
    const formMessage = document.getElementById("formMessage");

    if (!formMessage) return;

    formMessage.textContent = message;
    formMessage.className = `alert alert-${type} mt-3`;
    formMessage.classList.remove("d-none");
}


function updateSubmitButton(isLoading) {
    const submitButton = document.getElementById("createWorkflowButton");

    if (!submitButton) return;

    if (isLoading) {

        submitButton.disabled = true;

        submitButton.innerHTML = `
            <span class="spinner-border spinner-border-sm me-2"></span>
            Running workflow...
        `;

    } else {

        submitButton.disabled = false;
        submitButton.textContent = "Create & Run";
    }
}


async function createAndRunWorkflow(event) {
    event.preventDefault();

    const objectiveInput = document.getElementById("objectiveInput");
    const csvFileInput = document.getElementById("csvFile");

    const objective = objectiveInput?.value.trim();
    const csvFile = csvFileInput?.files?.[0];

    if (!objective) {
        showFormMessage("Please enter a business objective.", "warning");
        return;
    }

    if (!csvFile) {
        showFormMessage("Please upload a CSV dataset.", "warning");
        return;
    }

    if (!csvFile.name.toLowerCase().endsWith(".csv")) {
        showFormMessage("Please select a CSV file.", "warning");
        return;
    }

    updateSubmitButton(true);
    showFormMessage("Creating your workflow...", "info");

    try {

        const createResponse = await fetch(`${API_BASE}/workflows/`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                objective: objective
            })
        });

        const workflow = await getResponseData(createResponse);

        const workflowId = workflow.id || workflow.workflow_id;

        if (!workflowId) {
            throw new Error("The API did not return a workflow ID.");
        }

        showFormMessage(
            `Workflow #${workflowId} created. Running your AI agents...`,
            "info"
        );

        const formData = new FormData();
        formData.append("file", csvFile);

        const runResponse = await fetch(
            `${API_BASE}/workflows/${workflowId}/run`,
            {
                method: "POST",
                body: formData
            }
        );

        const execution = await getResponseData(runResponse);

        if (execution.status === "failed") {

            showFormMessage(
                `Workflow #${workflowId} failed. Check the execution details.`,
                "danger"
            );

        } else if (execution.status === "pending_approval") {

            showFormMessage(
                `Workflow #${workflowId} is awaiting management approval. Open the Review button in the workflow table.`,
                "info"
            );

        } else {

            showFormMessage(
                `Workflow #${workflowId} completed successfully! Your report is being refreshed.`,
                "success"
            );
        }

        await refreshDashboard();

        if (execution.status !== "failed") {

            setTimeout(() => {

                const modalElement = document.getElementById("workflowModal");

                if (modalElement) {
                    const modal = bootstrap.Modal.getInstance(modalElement);
                    modal?.hide();
                }

                document.getElementById("workflowForm")?.reset();

                const formMessage = document.getElementById("formMessage");

                if (formMessage) {
                    formMessage.classList.add("d-none");
                }

            }, 1500);
        }

    } catch (error) {

        console.error("Workflow execution error:", error);

        showFormMessage(
            `Something went wrong: ${error.message}`,
            "danger"
        );

        await refreshDashboard();

    } finally {

        updateSubmitButton(false);
    }
}


// ==========================================
// DASHBOARD REFRESH
// ==========================================

async function refreshDashboard() {

    await Promise.all([
        fetchWorkflows(),
        loadStatistics(),
        loadReports()
    ]);
}


// ==========================================
// EVENT LISTENERS
// ==========================================

// WORKFLOW TABLE: DETAILS, APPROVAL AND HISTORY

tableContainer?.addEventListener("click", event => {

    // WORKFLOW DETAILS

    const detailsButton = event.target.closest(
        "[data-details-action='open']"
    );

    if (detailsButton) {

        const workflowId = Number(
            detailsButton.dataset.workflowId
        );

        if (!Number.isInteger(workflowId) || workflowId <= 0) {
            alert("Invalid workflow ID.");
            return;
        }

        openWorkflowDetails(workflowId);
        return;
    }

    // MANAGEMENT APPROVAL REVIEW

    const approvalButton = event.target.closest(
        "[data-approval-action='review']"
    );

    if (approvalButton) {

        const workflowId = Number(
            approvalButton.dataset.workflowId
        );

        if (!Number.isInteger(workflowId) || workflowId <= 0) {
            alert("Invalid workflow ID.");
            return;
        }

        openApprovalReview(workflowId);
        return;
    }

    // AGENT EXECUTION HISTORY

    const historyButton = event.target.closest(
        "[data-execution-action='history']"
    );

    if (historyButton) {

        const workflowId = Number(
            historyButton.dataset.workflowId
        );

        if (!Number.isInteger(workflowId) || workflowId <= 0) {
            alert("Invalid workflow ID.");
            return;
        }

        openExecutionHistory(workflowId);
        return;
    }

});


// ==========================================
// REPORT CENTER: PREVIEW, MD AND PDF
// ==========================================

reportsContainer?.addEventListener("click", event => {

    const reportButton = event.target.closest(
        "[data-report-action]"
    );

    if (!reportButton) return;

    const reportId = Number(
        reportButton.dataset.reportId
    );

    const action = reportButton.dataset.reportAction;

    if (!Number.isInteger(reportId) || reportId <= 0) {
        alert("Invalid report ID.");
        return;
    }

    // REPORT PREVIEW

    if (action === "open") {

        openReport(reportId);
        return;
    }

    // MARKDOWN DOWNLOAD

    if (action === "markdown") {

        downloadReport(reportId, "markdown");
        return;
    }

    // PDF DOWNLOAD

    if (action === "pdf") {

        downloadReport(reportId, "pdf");
        return;
    }

});


// ==========================================
// APPROVAL BUTTONS
// ==========================================

document.getElementById("approveWorkflowButton")
    ?.addEventListener("click", () => {
        submitApprovalDecision(true);
    });


document.getElementById("rejectWorkflowButton")
    ?.addEventListener("click", () => {
        submitApprovalDecision(false);
    });


// ==========================================
// SEARCH, FILTER AND SORT
// ==========================================

searchInput?.addEventListener("input", () => {
    renderWorkflows();
});


statusFilter?.addEventListener("change", () => {
    currentPage = 1;
    fetchWorkflows();
});


sortSelect?.addEventListener("change", () => {
    currentPage = 1;
    fetchWorkflows();
});


// ==========================================
// PAGINATION BUTTONS
// ==========================================

document.getElementById("previousPage")
    ?.addEventListener("click", () => {

        if (currentPage > 1) {
            currentPage--;
            fetchWorkflows();
        }
    });


document.getElementById("nextPage")
    ?.addEventListener("click", () => {

        if (currentPage < totalPages) {
            currentPage++;
            fetchWorkflows();
        }
    });


// ==========================================
// REPORT REFRESH BUTTON
// ==========================================

refreshReportsButton?.addEventListener("click", () => {
    loadReports();
});


// ==========================================
// WORKFLOW FORM SUBMISSION
// ==========================================

document.getElementById("workflowForm")
    ?.addEventListener("submit", createAndRunWorkflow);


// ==========================================
// INITIALIZE APPLICATION
// ==========================================

document.addEventListener("DOMContentLoaded", () => {
    refreshDashboard();
});

// ==========================================
// PAGE NAVIGATION
// ==========================================

const pageTitles = {
    dashboardPage: "Overview",
    workflowsPage: "Workflows",
    reportsPage: "Reports",
    managementPage: "Workflow Management"
};

document.querySelectorAll("[data-page-target]").forEach(link => {

    link.addEventListener("click", event => {

        event.preventDefault();

        const targetId = link.dataset.pageTarget;
        const targetPage = document.getElementById(targetId);

        if (!targetPage) return;

        // Hide all pages
        document.querySelectorAll(".page-section").forEach(page => {
            page.classList.add("d-none");
        });

        // Show selected page
        targetPage.classList.remove("d-none");

        // Update active sidebar link
        document.querySelectorAll("[data-page-target]").forEach(navLink => {
            navLink.classList.remove("active");
        });

        link.classList.add("active");

        // Update page heading
        const title = document.getElementById("pageTitle");

        if (title) {
            title.textContent = pageTitles[targetId] || "Workspace";
        }

        // Refresh relevant page data
        if (targetId === "workflowsPage") {
            fetchWorkflows();
        }

        if (targetId === "reportsPage") {
            loadReports();
        }

    });

});

// ==========================================
// NEW WORKFLOW BUTTON
// ==========================================

const openWorkflowButton = document.getElementById("openWorkflowButton");
const workflowModalElement = document.getElementById("workflowModal");

if (openWorkflowButton && workflowModalElement) {

    openWorkflowButton.addEventListener("click", () => {

        const modal = bootstrap.Modal.getOrCreateInstance(
            workflowModalElement
        );

        modal.show();

    });

}
// ==========================================
// SINGLE WORKFLOW DELETION
// ==========================================

async function loadDeletionWorkflows() {
    const container = document.getElementById("singleDeleteContainer");

    if (!container) return;

    try {
        deletionWorkflows = await getAllWorkflowsForReports();
        renderBulkDeletion();
        renderDeleteAll();

        if (deletionWorkflows.length === 0) {
            container.innerHTML = `
                <p class="text-muted">There are no workflows available to delete.</p>
            `;
            return;
        }

        container.innerHTML = `
            <div class="mb-3">
                <label for="singleWorkflowSelect" class="form-label">
                    Select a workflow
                </label>

                <select id="singleWorkflowSelect" class="form-select">
                    <option value="">Choose a workflow...</option>

                    ${deletionWorkflows.map(workflow => `
                        <option value="${workflow.id}">
                            #${workflow.id} - ${escapeHTML(workflow.objective || "Untitled workflow")}
                        </option>
                    `).join("")}
                </select>
            </div>

            <button
                type="button"
                id="singleDeleteButton"
                class="btn btn-danger"
                disabled
            >
                <i class="bi bi-trash"></i>
                Delete Selected Workflow
            </button>
        `;

        const select = document.getElementById("singleWorkflowSelect");
        const deleteButton = document.getElementById("singleDeleteButton");

        select.addEventListener("change", () => {
            deleteButton.disabled = !select.value;
        });

        deleteButton.addEventListener("click", deleteSingleWorkflow);

    } catch (error) {
        console.error("Error loading workflows for deletion:", error);

        container.innerHTML = `
            <p class="text-danger">
                Unable to load workflows. Please try again.
            </p>
        `;
    }
}


async function deleteSingleWorkflow() {
    if (deletionInProgress) return;

    const select = document.getElementById("singleWorkflowSelect");

    if (!select || !select.value) return;

    const workflowId = Number(select.value);

    const selectedWorkflow = deletionWorkflows.find(
        workflow => workflow.id === workflowId
    );

    if (!selectedWorkflow) return;

    const confirmed = confirm(
        `Are you sure you want to delete Workflow #${workflowId}?\n\n` +
        `Objective: ${selectedWorkflow.objective || "Untitled workflow"}\n\n` +
        `Its associated agent executions and reports will also be deleted.`
    );

    if (!confirmed) return;

    deletionInProgress = true;

    try {
        const response = await fetch(
            `${API_BASE}/workflows/${workflowId}`,
            {
                method: "DELETE"
            }
        );

        await getResponseData(response);

        alert(`Workflow #${workflowId} was deleted successfully.`);

        await refreshDashboard();
        await loadDeletionWorkflows();

    } catch (error) {
        console.error("Error deleting workflow:", error);

        alert("Unable to delete this workflow. Please try again.");

    } finally {
        deletionInProgress = false;
    }
}


// ==========================================
// LOAD DELETION PAGE DATA
// ==========================================

document.querySelectorAll('[data-page-target="managementPage"]').forEach(link => {
    link.addEventListener("click", () => {
        loadDeletionWorkflows();
    });
});
// ==========================================
// BULK WORKFLOW DELETION
// ==========================================

function renderBulkDeletion() {
    const container = document.getElementById("bulkDeleteContainer");

    if (!container) return;

    if (deletionWorkflows.length === 0) {
        container.innerHTML = `
            <p class="text-muted">There are no workflows available to delete.</p>
        `;
        return;
    }

    container.innerHTML = `
        <div class="d-flex justify-content-between align-items-center mb-3">
            <label class="form-label mb-0">
                Select workflows to delete
            </label>

            <span class="badge bg-secondary" id="selectedWorkflowCount">
                0 selected
            </span>
        </div>

        <div class="table-responsive">
            <table class="table table-dark table-hover align-middle">
                <thead>
                    <tr>
                        <th>
                            <input
                                type="checkbox"
                                id="selectAllWorkflows"
                                class="form-check-input"
                            >
                        </th>
                        <th>ID</th>
                        <th>Objective</th>
                        <th>Status</th>
                    </tr>
                </thead>

                <tbody>
                    ${deletionWorkflows.map(workflow => `
                        <tr>
                            <td>
                                <input
                                    type="checkbox"
                                    class="form-check-input bulk-workflow-checkbox"
                                    value="${workflow.id}"
                                >
                            </td>
                            <td>#${workflow.id}</td>
                            <td>${escapeHTML(workflow.objective || "Untitled workflow")}</td>
                            <td>${escapeHTML(workflow.status || "N/A")}</td>
                        </tr>
                    `).join("")}
                </tbody>
            </table>
        </div>

        <button
            type="button"
            id="bulkDeleteButton"
            class="btn btn-danger mt-3"
            disabled
        >
            <i class="bi bi-trash"></i>
            Delete Selected Workflows
        </button>
    `;

    selectedWorkflowIds.clear();

    const checkboxes = document.querySelectorAll(
        ".bulk-workflow-checkbox"
    );

    const selectAll = document.getElementById("selectAllWorkflows");
    const deleteButton = document.getElementById("bulkDeleteButton");

    checkboxes.forEach(checkbox => {
        checkbox.addEventListener("change", () => {
            const id = Number(checkbox.value);

            if (checkbox.checked) {
                selectedWorkflowIds.add(id);
            } else {
                selectedWorkflowIds.delete(id);
            }

            updateBulkDeletionControls();
        });
    });

    selectAll.addEventListener("change", () => {
        checkboxes.forEach(checkbox => {
            checkbox.checked = selectAll.checked;

            const id = Number(checkbox.value);

            if (selectAll.checked) {
                selectedWorkflowIds.add(id);
            } else {
                selectedWorkflowIds.delete(id);
            }
        });

        updateBulkDeletionControls();
    });

    deleteButton.addEventListener("click", deleteSelectedWorkflows);
}


function updateBulkDeletionControls() {
    const countElement = document.getElementById("selectedWorkflowCount");
    const deleteButton = document.getElementById("bulkDeleteButton");
    const selectAll = document.getElementById("selectAllWorkflows");

    if (countElement) {
        countElement.textContent = `${selectedWorkflowIds.size} selected`;
    }

    if (deleteButton) {
        deleteButton.disabled =
            selectedWorkflowIds.size === 0 || deletionInProgress;
    }

    if (selectAll) {
        const total = document.querySelectorAll(
            ".bulk-workflow-checkbox"
        ).length;

        selectAll.checked =
            total > 0 && selectedWorkflowIds.size === total;

        selectAll.indeterminate =
            selectedWorkflowIds.size > 0 &&
            selectedWorkflowIds.size < total;
    }
}


async function deleteSelectedWorkflows() {
    if (deletionInProgress || selectedWorkflowIds.size === 0) return;

    const idsToDelete = Array.from(selectedWorkflowIds);

    const confirmed = confirm(
        `Are you sure you want to delete ${idsToDelete.length} selected workflow(s)?\n\n` +
        `Their associated agent executions and reports will also be deleted.`
    );

    if (!confirmed) return;

    deletionInProgress = true;
    updateBulkDeletionControls();

    const results = {
        successful: [],
        failed: []
    };

    try {
        for (const id of idsToDelete) {
            try {
                const response = await fetch(
                    `${API_BASE}/workflows/${id}`,
                    {
                        method: "DELETE"
                    }
                );

                await getResponseData(response);
                results.successful.push(id);

            } catch (error) {
                console.error(`Failed to delete workflow #${id}:`, error);
                results.failed.push(id);
            }
        }

        await refreshDashboard();
        await loadDeletionWorkflows();

        if (results.failed.length === 0) {
            alert(
                `Successfully deleted ${results.successful.length} workflow(s).`
            );
        } else {
            alert(
                `Deleted: ${results.successful.length}\n` +
                `Failed: ${results.failed.length}\n\n` +
                `Failed workflow IDs: ${results.failed.join(", ")}`
            );
        }

    } finally {
        deletionInProgress = false;
        selectedWorkflowIds.clear();
        renderBulkDeletion();
    }
}
// ==========================================
// DELETE ALL WORKFLOWS
// ==========================================

function renderDeleteAll() {
    const container = document.getElementById("deleteAllContainer");

    if (!container) return;

    container.innerHTML = `
        <div class="mb-3">
            <p class="text-muted">
                Permanently delete all workflows and their associated
                agent executions and reports.
            </p>

            <p>
                Total workflows:
                <strong>${deletionWorkflows.length}</strong>
            </p>
        </div>

        <button
            type="button"
            id="deleteAllWorkflowsButton"
            class="btn btn-danger"
            ${deletionWorkflows.length === 0 || deletionInProgress ? "disabled" : ""}
        >
            <i class="bi bi-trash3"></i>
            Delete All Workflows
        </button>
    `;

    const button = document.getElementById("deleteAllWorkflowsButton");

    button.addEventListener("click", deleteAllWorkflows);
}


async function deleteAllWorkflows() {
    if (deletionInProgress || deletionWorkflows.length === 0) return;

    const total = deletionWorkflows.length;

    const confirmed = confirm(
        `WARNING: You are about to delete ALL ${total} workflows.\n\n` +
        `All associated agent executions and reports will also be deleted.\n\n` +
        `This action cannot be undone.`
    );

    if (!confirmed) return;

    const confirmationText = prompt(
        `To confirm permanent deletion of all ${total} workflows, type DELETE ALL:`
    );

    if (confirmationText !== "DELETE ALL") {
        alert("Confirmation did not match. No workflows were deleted.");
        return;
    }

    deletionInProgress = true;

    renderDeleteAll();

    const idsToDelete = deletionWorkflows.map(workflow => workflow.id);

    const results = {
        successful: [],
        failed: []
    };

    try {
        for (const id of idsToDelete) {
            try {
                const response = await fetch(
                    `${API_BASE}/workflows/${id}`,
                    {
                        method: "DELETE"
                    }
                );

                await getResponseData(response);
                results.successful.push(id);

            } catch (error) {
                console.error(`Failed to delete workflow #${id}:`, error);
                results.failed.push(id);
            }
        }

        await refreshDashboard();
        await loadDeletionWorkflows();

        if (results.failed.length === 0) {
            alert(`All ${results.successful.length} workflows were deleted successfully.`);
        } else {
            alert(
                `Successfully deleted: ${results.successful.length}\n` +
                `Failed: ${results.failed.length}\n\n` +
                `Failed IDs: ${results.failed.join(", ")}`
            );
        }

    } finally {
        deletionInProgress = false;
        await loadDeletionWorkflows();
    }
}