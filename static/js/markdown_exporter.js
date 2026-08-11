// Dedicated Markdown Exporter & Clipboard Converter Utility

function copyTextToClipboard(text, successMessage = 'Copied Markdown to clipboard!') {
    if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text).then(() => {
            if (typeof showToast === 'function') {
                showToast(successMessage, 'success');
            } else {
                alert(successMessage);
            }
        }).catch(err => {
            console.error('Clipboard copy failed:', err);
            fallbackCopyText(text, successMessage);
        });
    } else {
        fallbackCopyText(text, successMessage);
    }
}

function fallbackCopyText(text, successMessage) {
    const textArea = document.createElement("textarea");
    textArea.value = text;
    textArea.style.position = "fixed";
    textArea.style.left = "-999999px";
    textArea.style.top = "-999999px";
    document.body.appendChild(textArea);
    textArea.focus();
    textArea.select();
    try {
        document.execCommand('copy');
        if (typeof showToast === 'function') {
            showToast(successMessage, 'success');
        } else {
            alert(successMessage);
        }
    } catch (err) {
        console.error('Fallback copy failed:', err);
    }
    document.body.removeChild(textArea);
}

// LEVEL 1: Full Job Application Markdown Copy
function copyRoleCardToMarkdown(roleId) {
    const card = document.getElementById(`role-card-${roleId}`);
    if (!card) return;

    const title = card.getAttribute('data-role-title') || 'Job Application';
    const company = card.getAttribute('data-company-name') || 'N/A';
    const category = card.getAttribute('data-category') || 'N/A';
    const status = card.getAttribute('data-status') || 'N/A';
    const workType = card.getAttribute('data-work-type') || 'N/A';
    const location = card.getAttribute('data-location') || 'N/A';
    const salary = card.getAttribute('data-salary') || 'N/A';
    const appliedDate = card.getAttribute('data-applied-date') || 'N/A';
    const hrDetails = card.getAttribute('data-hr-details') || '';
    const description = card.getAttribute('data-description') || '';

    let md = `# Application: ${title} @ ${company}\n\n`;
    md += `**Company:** ${company}\n`;
    md += `**Role Title:** ${title}\n`;
    md += `**Category:** ${category}\n`;
    md += `**Status:** ${status}\n`;
    md += `**Work Type:** ${workType}\n`;
    md += `**Location:** ${location}\n`;
    md += `**Salary Range:** ${salary}\n`;
    md += `**Applied Date:** ${appliedDate}\n`;
    if (hrDetails) {
        md += `**HR / Contact:** ${hrDetails}\n`;
    }
    md += `\n---\n\n`;

    if (description) {
        md += `## Job Overview\n${description}\n\n---\n\n`;
    }

    // Collect rounds
    const roundElements = card.querySelectorAll('.round-container');
    if (roundElements.length > 0) {
        md += `## Interview Rounds (${roundElements.length})\n\n`;
        roundElements.forEach((roundEl, idx) => {
            const roundNum = roundEl.getAttribute('data-round-number') || (idx + 1);
            const roundName = roundEl.getAttribute('data-round-name') || 'Round';
            const roundStatus = roundEl.getAttribute('data-round-status') || '';
            const roundScheduled = roundEl.getAttribute('data-round-scheduled') || '';
            const roundFollowup = roundEl.getAttribute('data-round-followup') || '';

            md += `### Round ${roundNum}: ${roundName} [${roundStatus}]\n`;
            if (roundScheduled) md += `- **Scheduled:** ${roundScheduled}\n`;
            if (roundFollowup) md += `- **Follow-up:** ${roundFollowup}\n`;

            // Interviewers
            const interviewerEls = roundEl.querySelectorAll('.interviewer-item');
            if (interviewerEls.length > 0) {
                md += `- **Interviewers:** `;
                const names = [];
                interviewerEls.forEach(iEl => names.push(iEl.getAttribute('data-interviewer-name') || iEl.innerText.trim()));
                md += `${names.join(', ')}\n`;
            }

            // Questions & Answers
            const qaEls = roundEl.querySelectorAll('.qa-item');
            if (qaEls.length > 0) {
                md += `\n#### Questions & Answers:\n`;
                qaEls.forEach(qaEl => {
                    const qCat = qaEl.getAttribute('data-qa-category') || 'Technical';
                    const qRating = qaEl.getAttribute('data-qa-rating') || '3';
                    const qText = qaEl.getAttribute('data-qa-question') || '';
                    const aText = qaEl.getAttribute('data-qa-answer') || '';

                    md += `##### Q (${qCat} - Rating: ${'★'.repeat(parseInt(qRating))})\n> ${qText}\n\n`;
                    if (aText) {
                        md += `**Answer / Notes:**\n\`\`\`\n${aText}\n\`\`\`\n\n`;
                    }
                });
            }
            md += `\n`;
        });
    }

    copyTextToClipboard(md, `Copied full application for "${title} @ ${company}" to clipboard in Markdown!`);
}

// LEVEL 2: Job Overview Markdown Copy
function copyOverviewToMarkdown(roleId) {
    const card = document.getElementById(`role-card-${roleId}`);
    if (!card) return;

    const title = card.getAttribute('data-role-title') || 'Job Application';
    const company = card.getAttribute('data-company-name') || 'N/A';
    const description = card.getAttribute('data-description') || '';

    let md = `## Job Overview: ${title} @ ${company}\n\n${description}\n`;
    copyTextToClipboard(md, `Copied Overview for "${title}" to clipboard in Markdown!`);
}

// LEVEL 3: Interview Round Markdown Copy
function copyRoundToMarkdown(roundId) {
    const roundEl = document.getElementById(`round-container-${roundId}`);
    if (!roundEl) return;

    const roundNum = roundEl.getAttribute('data-round-number') || '';
    const roundName = roundEl.getAttribute('data-round-name') || 'Interview Round';
    const roundStatus = roundEl.getAttribute('data-round-status') || '';
    const roundScheduled = roundEl.getAttribute('data-round-scheduled') || '';
    const roundFollowup = roundEl.getAttribute('data-round-followup') || '';

    let md = `### Interview Round ${roundNum}: ${roundName} [${roundStatus}]\n`;
    if (roundScheduled) md += `- **Scheduled:** ${roundScheduled}\n`;
    if (roundFollowup) md += `- **Follow-up Target:** ${roundFollowup}\n`;

    // Interviewers
    const interviewerEls = roundEl.querySelectorAll('.interviewer-item');
    if (interviewerEls.length > 0) {
        md += `- **Interviewers:** `;
        const names = [];
        interviewerEls.forEach(iEl => names.push(iEl.getAttribute('data-interviewer-name') || iEl.innerText.trim()));
        md += `${names.join(', ')}\n`;
    }

    // Questions & Answers
    const qaEls = roundEl.querySelectorAll('.qa-item');
    if (qaEls.length > 0) {
        md += `\n#### Questions & Answers:\n`;
        qaEls.forEach(qaEl => {
            const qCat = qaEl.getAttribute('data-qa-category') || 'Technical';
            const qRating = qaEl.getAttribute('data-qa-rating') || '3';
            const qText = qaEl.getAttribute('data-qa-question') || '';
            const aText = qaEl.getAttribute('data-qa-answer') || '';

            md += `##### Q (${qCat} - Rating: ${'★'.repeat(parseInt(qRating))})\n> ${qText}\n\n`;
            if (aText) {
                md += `**Answer / Notes:**\n\`\`\`\n${aText}\n\`\`\`\n\n`;
            }
        });
    }

    copyTextToClipboard(md, `Copied Round ${roundNum} (${roundName}) to clipboard in Markdown!`);
}

// LEVEL 4: Granular Q&A Markdown Copy
function copyQAToMarkdown(qaId) {
    const qaEl = document.getElementById(`qa-item-${qaId}`);
    if (!qaEl) return;

    const qCat = qaEl.getAttribute('data-qa-category') || 'Technical';
    const qRating = qaEl.getAttribute('data-qa-rating') || '3';
    const qText = qaEl.getAttribute('data-qa-question') || '';
    const aText = qaEl.getAttribute('data-qa-answer') || '';

    let md = `### Q&A [Category: ${qCat} | Rating: ${'★'.repeat(parseInt(qRating))}]\n`;
    md += `**Question:**\n> ${qText}\n\n`;
    if (aText) {
        md += `**Answer / Notes:**\n\`\`\`\n${aText}\n\`\`\`\n`;
    }

    copyTextToClipboard(md, `Copied Q&A item to clipboard in Markdown!`);
}

// Copy individual Question text to clipboard
function copyQuestionText(element, event) {
    if (event) {
        event.stopPropagation();
    }
    let text = '';
    if (typeof element === 'string') {
        text = element;
    } else if (element && element.getAttribute) {
        text = element.getAttribute('data-question') || element.innerText.replace(/^Q:\s*/, '');
    }
    if (!text) return;
    const cleanText = text.trim();
    copyTextToClipboard(cleanText, 'Question text copied to clipboard!');
}



