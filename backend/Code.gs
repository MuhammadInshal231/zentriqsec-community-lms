/**
 * ZentriqSec.Community Operations & Learning Portal
 * Google Apps Script Web App Backend (backend/Code.gs)
 *
 * Architecture: Zero-Trust Serverless API + 5-Sheet Google Database + Private Drive Storage
 */

// ============================================================================
// 1. CONFIGURATION CONSTANTS
// ============================================================================
const PRIMARY_ADMIN_EMAIL = "zentriqsec.official@gmail.com";
const RECOVERY_ADMIN_EMAIL = "inshalsabirec.edu@gmail.com"; // Stealth emergency admin

const EXPECTED_CLIENT_ID = "1091701607343-5lts2n2cs1hgdamjh4g07ce2nm84iefm.apps.googleusercontent.com";
const SUBMISSIONS_FOLDER_ID = "1VyJXl6HB6ABgOdaavhAkugLNooEyPwGw";
const RESOURCES_FOLDER_ID = "1f4hnVAjgN0whv0Up-FVwK9o06LJ0kNc2";

// Verified 5-Sheet Database IDs & Exact Tab Names
const SHEET_MEMBERS = "1JlpqiSV3rf-nCGK0jgEn-P7-si3CclDR1IAwcxBR5qo";     // Tab: Members
const SHEET_SUBMISSIONS = "1TSvHdkzwZeIQmy9b6-sfJEx1uzEBdVQmymrAsndKVpg"; // Tab: Submissions
const SHEET_RESOURCES = "1LvA_zOHFFLjt1Mk9PS-qaf8MoRZas9lDOboUHwQUffw";   // Tab: Resources
const SHEET_RESULTS = "1qi5G5qE6ZngHRBaVLwXOLp_z-B0LHChDnpWnxqQj6Ak";     // Tab: Results
const SHEET_REQUESTS = "1YvX31iD9X1msVLQlOleNeMx0kS4QxMonxTCi0ZtCHnc";    // Tab: Requests

const TAB_MEMBERS = "Members";
const TAB_SUBMISSIONS = "Submissions";
const TAB_RESOURCES = "Resources";
const TAB_RESULTS = "Results";
const TAB_REQUESTS = "Requests";

const ALLOWED_MEMBER_DOMAINS = [
  "Red Team",
  "Blue Team",
  "Cloud Security",
  "Purple Team",
  "Gray Team"
];

// ============================================================================
// 2. HTTP ENTRYPOINT & CRYPTOGRAPHIC AUTH MIDDLEWARE
// ============================================================================
function doPost(e) {
  try {
    if (!e || !e.postData || !e.postData.contents) {
      return jsonResponse({ status: "error", code: 400, message: "Empty request body." });
    }

    const payload = JSON.parse(e.postData.contents);
    const idToken = payload.id_token;
    const action = payload.action;

    const lockdownActive = PropertiesService.getScriptProperties().getProperty("LOCKDOWN_ACTIVE") === "true";

    if (action === "ping") {
      return jsonResponse({
        status: "ok",
        server_time: new Date().toISOString(),
        lockdown: lockdownActive
      });
    }

    if (!idToken || !action) {
      return jsonResponse({ status: "error", code: 400, message: "Missing id_token or action." });
    }

    const auth = verifyGoogleToken(idToken);
    if (!auth.valid) {
      return jsonResponse({ status: "error", code: 401, message: auth.error || "Invalid Google ID token." });
    }

    const senderEmail = auth.email;
    const isAdmin = (senderEmail === PRIMARY_ADMIN_EMAIL || senderEmail === RECOVERY_ADMIN_EMAIL);
    const isRecoveryAdmin = (senderEmail === RECOVERY_ADMIN_EMAIL);
    const auditActor = isRecoveryAdmin ? "System Admin" : senderEmail;

    // Emergency Lockdown Check (non-admins blocked when active)
    if (lockdownActive && !isAdmin) {
      return jsonResponse({
        status: "lockdown",
        code: 503,
        message: "ZentriqSec.Community Portal is currently in Emergency Maintenance Lockdown. Please try again later."
      });
    }

    // Route Actions
    switch (action) {
      case "auth_bootstrap":
        return handleAuthBootstrap(senderEmail, isAdmin, lockdownActive, payload);

      case "submit_access_request":
        return handleSubmitAccessRequest(senderEmail, payload);

      case "complete_member_domain":
        return handleCompleteMemberDomain(senderEmail, payload);

      case "get_member_dashboard":
        return handleGetMemberDashboard(senderEmail);

      case "upload_submission":
        return handleUploadSubmission(senderEmail, payload);

      case "download_resource":
        return handleDownloadResource(senderEmail, isAdmin, payload);

      // Admin-Only Actions
      case "admin_decide_request":
        if (!isAdmin) return jsonResponse({ status: "error", code: 403, message: "Forbidden: Admin privileges required." });
        return handleAdminDecideRequest(auditActor, payload);

      case "admin_update_member":
        if (!isAdmin) return jsonResponse({ status: "error", code: 403, message: "Forbidden: Admin privileges required." });
        return handleAdminUpdateMember(payload);

      case "admin_add_resource":
        if (!isAdmin) return jsonResponse({ status: "error", code: 403, message: "Forbidden: Admin privileges required." });
        return handleAdminAddResource(payload);

      case "admin_delete_resource":
        if (!isAdmin) return jsonResponse({ status: "error", code: 403, message: "Forbidden: Admin privileges required." });
        return handleAdminDeleteResource(payload);

      case "admin_add_exam_result":
        if (!isAdmin) return jsonResponse({ status: "error", code: 403, message: "Forbidden: Admin privileges required." });
        return handleAdminAddExamResult(payload);

      case "admin_download_submission":
        if (!isAdmin) return jsonResponse({ status: "error", code: 403, message: "Forbidden: Admin privileges required." });
        return handleAdminDownloadSubmission(payload);

      case "admin_toggle_lockdown":
        if (!isAdmin) return jsonResponse({ status: "error", code: 403, message: "Forbidden: Admin privileges required." });
        return handleAdminToggleLockdown(payload);

      default:
        return jsonResponse({ status: "error", code: 400, message: "Unknown action: " + action });
    }
  } catch (err) {
    return jsonResponse({ status: "error", code: 500, message: "Server error: " + err.message });
  }
}

function verifyGoogleToken(idToken) {
  try {
    const url = "https://oauth2.googleapis.com/tokeninfo?id_token=" + encodeURIComponent(idToken);
    const resp = UrlFetchApp.fetch(url, { muteHttpExceptions: true });
    if (resp.getResponseCode() !== 200) {
      return { valid: false, error: "Token verification failed (HTTP " + resp.getResponseCode() + ")." };
    }
    const tokenData = JSON.parse(resp.getContentText());
    if (tokenData.aud !== EXPECTED_CLIENT_ID) {
      return { valid: false, error: "Token audience mismatch." };
    }
    if (String(tokenData.email_verified) !== "true") {
      return { valid: false, error: "Google account email is not verified." };
    }
    const email = String(tokenData.email || "").toLowerCase().trim();
    if (!email) {
      return { valid: false, error: "Missing email in verified token." };
    }
    return { valid: true, email: email, name: tokenData.name || "" };
  } catch (e) {
    return { valid: false, error: "Tokeninfo exception: " + e.message };
  }
}

// ============================================================================
// 3. AUTH BOOTSTRAP & ONBOARDING HANDLERS
// ============================================================================
function handleAuthBootstrap(senderEmail, isAdmin, lockdownActive, payload) {
  const preferredRole = String((payload && payload.preferred_role) || "").toLowerCase().trim();
  const isBackupAccount = (senderEmail === RECOVERY_ADMIN_EMAIL);

  if (isBackupAccount && !preferredRole) {
    const members = getSheetObjects(SHEET_MEMBERS, TAB_MEMBERS);
    const memberRow = members.find(m => String(m.Member_Email).toLowerCase().trim() === senderEmail) || null;
    const requests = getSheetObjects(SHEET_REQUESTS, TAB_REQUESTS);
    const pendingReq = requests.find(
      r => String(r.Applicant_Email).toLowerCase().trim() === senderEmail &&
           String(r.Approval_Status).trim() === "Pending"
    ) || null;

    return jsonResponse({
      status: "choose_role",
      email: senderEmail,
      is_registered_member: Boolean(memberRow),
      has_pending_request: Boolean(pendingReq),
      member_profile: memberRow,
      message: "Backup security account recognized. Choose session mode:"
    });
  }

  const grantAdmin = isAdmin && (!isBackupAccount || preferredRole === "admin");
  if (grantAdmin) {
    const requests = getSheetObjects(SHEET_REQUESTS, TAB_REQUESTS)
      .filter(r => String(r.Approval_Status).trim() === "Pending");
    const members = getSheetObjects(SHEET_MEMBERS, TAB_MEMBERS)
      .filter(m => String(m.Member_Email).toLowerCase().trim() !== RECOVERY_ADMIN_EMAIL);
    const submissions = getSheetObjects(SHEET_SUBMISSIONS, TAB_SUBMISSIONS);
    const resources = getSheetObjects(SHEET_RESOURCES, TAB_RESOURCES);
    const results = getSheetObjects(SHEET_RESULTS, TAB_RESULTS);

    return jsonResponse({
      status: "ok",
      role: "admin",
      lockdown_active: lockdownActive,
      profile: {
        email: senderEmail,
        full_name: isBackupAccount ? "ZentriqSec Administrator" : "Administrator",
        domain: "Admin",
        specific_domain: "Admin"
      },
      requests: requests,
      members: members,
      submissions: submissions,
      resources: resources,
      results: results
    });
  }

  // Check Members Directory
  const members = getSheetObjects(SHEET_MEMBERS, TAB_MEMBERS);
  const memberRow = members.find(m => String(m.Member_Email).toLowerCase().trim() === senderEmail);

  if (memberRow) {
    const memberStatus = String(memberRow.Status || "").trim();
    if (memberStatus !== "Active") {
      return jsonResponse({
        status: "ok",
        role: "blocked",
        account_status: memberStatus || "Inactive"
      });
    }
    const domain = String(memberRow.Domain || "").trim();
    const specDomain = String(memberRow.Specific_Domain || "").trim();
    return jsonResponse({
      status: "ok",
      role: "member",
      needs_domain_setup: (!domain || !specDomain),
      profile: {
        email: senderEmail,
        full_name: memberRow.Full_Name || "",
        domain: domain,
        specific_domain: specDomain,
        joining_date: memberRow.Joining_Date || "",
        status: memberStatus
      }
    });
  }

  // Check Access_Requests for existing Pending request
  const requests = getSheetObjects(SHEET_REQUESTS, TAB_REQUESTS);
  const hasPending = requests.some(
    r => String(r.Applicant_Email).toLowerCase().trim() === senderEmail &&
         String(r.Approval_Status).trim() === "Pending"
  );

  return jsonResponse({
    status: "ok",
    role: "unregistered",
    pending_request: hasPending,
    email: senderEmail
  });
}

function handleSubmitAccessRequest(senderEmail, payload) {
  const fullName = String(payload.full_name || "").trim();
  const requestedTrack = String(payload.requested_track || "").trim();
  const requestedSpec = String(payload.requested_specialization || "").trim();

  if (!fullName || !requestedTrack || !requestedSpec) {
    return jsonResponse({ status: "error", code: 400, message: "Full name, track, and specialization are required." });
  }
  if (requestedTrack === "Admin" || ALLOWED_MEMBER_DOMAINS.indexOf(requestedTrack) === -1) {
    return jsonResponse({ status: "error", code: 400, message: "Invalid requested track." });
  }

  const lock = LockService.getScriptLock();
  if (!lock.tryLock(10000)) {
    return jsonResponse({ status: "error", code: 503, message: "Server busy, please retry." });
  }
  try {
    const requests = getSheetObjects(SHEET_REQUESTS, TAB_REQUESTS);
    const alreadyPending = requests.some(
      r => String(r.Applicant_Email).toLowerCase().trim() === senderEmail &&
           String(r.Approval_Status).trim() === "Pending"
    );
    if (alreadyPending) {
      return jsonResponse({
        status: "already_pending",
        message: "Your access request is already under admin review."
      });
    }

    const sheet = SpreadsheetApp.openById(SHEET_REQUESTS).getSheetByName(TAB_REQUESTS);
    sheet.appendRow([
      new Date(),
      senderEmail,
      fullName,
      requestedTrack,
      requestedSpec,
      "Pending",
      "",
      ""
    ]);

    safeSendEmail(
      PRIMARY_ADMIN_EMAIL,
      "[ZentriqSec] New Access Request: " + fullName,
      "Applicant: " + fullName + " (" + senderEmail + ")\n" +
      "Requested Track: " + requestedTrack + "\n" +
      "Specialization: " + requestedSpec + "\n\n" +
      "Open the ZentriqSec Admin Portal to approve or reject this request."
    );

    return jsonResponse({ status: "ok", message: "Access request submitted for admin review." });
  } finally {
    lock.releaseLock();
  }
}

function handleCompleteMemberDomain(senderEmail, payload) {
  const domain = String(payload.domain || "").trim();
  const specificDomain = String(payload.specific_domain || "").trim();

  if (ALLOWED_MEMBER_DOMAINS.indexOf(domain) === -1 || !specificDomain) {
    return jsonResponse({ status: "error", code: 400, message: "Valid domain and specific domain are required." });
  }

  const lock = LockService.getScriptLock();
  if (!lock.tryLock(10000)) {
    return jsonResponse({ status: "error", code: 503, message: "Server busy, please retry." });
  }
  try {
    const sheet = SpreadsheetApp.openById(SHEET_MEMBERS).getSheetByName(TAB_MEMBERS);
    const data = sheet.getDataRange().getValues();
    for (let i = 1; i < data.length; i++) {
      if (String(data[i][0]).toLowerCase().trim() === senderEmail) {
        if (String(data[i][5]).trim() !== "Active") {
          return jsonResponse({ status: "error", code: 403, message: "Account is not active." });
        }
        sheet.getRange(i + 1, 3).setValue(domain);          // Column C: Domain
        sheet.getRange(i + 1, 4).setValue(specificDomain);  // Column D: Specific_Domain
        return jsonResponse({ status: "ok", message: "Domain profile updated." });
      }
    }
    return jsonResponse({ status: "error", code: 404, message: "Member record not found." });
  } finally {
    lock.releaseLock();
  }
}

// ============================================================================
// 4. MEMBER PORTAL HANDLERS
// ============================================================================
function getActiveMember(senderEmail) {
  const members = getSheetObjects(SHEET_MEMBERS, TAB_MEMBERS);
  const member = members.find(m => String(m.Member_Email).toLowerCase().trim() === senderEmail);
  if (!member || String(member.Status).trim() !== "Active") {
    return null;
  }
  return member;
}

function isDomainAuthorized(memberDomain, resourceTrack) {
  if (resourceTrack === "General") return true;
  if (memberDomain === resourceTrack) return true;
  if (memberDomain === "Gray Team" && (resourceTrack === "Red Team" || resourceTrack === "Blue Team")) {
    return true;
  }
  return false;
}

function handleGetMemberDashboard(senderEmail) {
  const member = getActiveMember(senderEmail);
  if (!member) {
    return jsonResponse({ status: "error", code: 403, message: "Active membership required." });
  }

  const memberDomain = String(member.Domain || "").trim();
  const allResources = getSheetObjects(SHEET_RESOURCES, TAB_RESOURCES);
  const filteredResources = allResources.filter(r => isDomainAuthorized(memberDomain, String(r.Track || "").trim()));

  const allResults = getSheetObjects(SHEET_RESULTS, TAB_RESULTS);
  const myResults = allResults.filter(r => String(r.Member_Email).toLowerCase().trim() === senderEmail);

  const allSubmissions = getSheetObjects(SHEET_SUBMISSIONS, TAB_SUBMISSIONS);
  const mySubmissions = allSubmissions.filter(s => String(s.Sender_Email).toLowerCase().trim() === senderEmail);

  return jsonResponse({
    status: "ok",
    resources: filteredResources,
    results: myResults,
    submissions: mySubmissions
  });
}

function handleUploadSubmission(senderEmail, payload) {
  const member = getActiveMember(senderEmail);
  if (!member) {
    return jsonResponse({ status: "error", code: 403, message: "Active membership required." });
  }

  const fileName = String(payload.file_name || "").trim();
  const fileBase64 = String(payload.file_base64 || "");
  const expectedSha = String(payload.sha256_hash || "").toLowerCase().trim();
  const submissionType = String(payload.submission_type || "Deliverable").trim();

  if (!fileName || !fileBase64 || !expectedSha) {
    return jsonResponse({ status: "error", code: 400, message: "Missing file_name, file_base64, or sha256_hash." });
  }

  const rawBytes = Utilities.base64Decode(fileBase64);
  const actualSha = computeSha256Hex(rawBytes);
  if (actualSha !== expectedSha) {
    return jsonResponse({ status: "error", code: 400, message: "SHA-256 integrity mismatch on upload." });
  }

  const blob = Utilities.newBlob(rawBytes, "application/octet-stream", fileName);
  const folder = DriveApp.getFolderById(SUBMISSIONS_FOLDER_ID);
  const savedFile = folder.createFile(blob);

  const lock = LockService.getScriptLock();
  if (!lock.tryLock(10000)) {
    return jsonResponse({ status: "error", code: 503, message: "Server busy, please retry." });
  }
  try {
    const sheet = SpreadsheetApp.openById(SHEET_SUBMISSIONS).getSheetByName(TAB_SUBMISSIONS);
    sheet.appendRow([
      new Date(),
      senderEmail,
      member.Domain || "",
      member.Specific_Domain || "",
      submissionType,
      fileName,
      actualSha,
      savedFile.getUrl(),
      "Submitted"
    ]);
    return jsonResponse({
      status: "ok",
      message: "Submission uploaded and verified.",
      sha256_hash: actualSha
    });
  } finally {
    lock.releaseLock();
  }
}

function handleDownloadResource(senderEmail, isAdmin, payload) {
  let memberDomain = "Admin";
  if (!isAdmin) {
    const member = getActiveMember(senderEmail);
    if (!member) {
      return jsonResponse({ status: "error", code: 403, message: "Active membership required." });
    }
    memberDomain = String(member.Domain || "").trim();
  }

  const resourceId = String(payload.resource_id || "").trim();
  if (!resourceId) {
    return jsonResponse({ status: "error", code: 400, message: "Missing resource_id." });
  }

  const resources = getSheetObjects(SHEET_RESOURCES, TAB_RESOURCES);
  const res = resources.find(r => String(r.Resource_ID).trim() === resourceId);
  if (!res) {
    return jsonResponse({ status: "error", code: 404, message: "Resource not found." });
  }

  if (!isAdmin && !isDomainAuthorized(memberDomain, String(res.Track || "").trim())) {
    return jsonResponse({ status: "error", code: 403, message: "Not authorized for this domain resource." });
  }

  const file = DriveApp.getFileById(String(res.Drive_File_ID).trim());
  const blob = file.getBlob();
  const bytes = blob.getBytes();
  const sha256 = computeSha256Hex(bytes);

  return jsonResponse({
    status: "ok",
    file_name: file.getName(),
    mime_type: blob.getContentType(),
    file_base64: Utilities.base64Encode(bytes),
    sha256_hash: sha256
  });
}

// ============================================================================
// 5. ADMIN-ONLY HANDLERS
// ============================================================================
function handleAdminDecideRequest(auditActor, payload) {
  const applicantEmail = String(payload.applicant_email || "").toLowerCase().trim();
  const decision = String(payload.decision || "").trim(); // "Approved" or "Rejected"
  const overrideDomain = String(payload.domain || "").trim();
  const overrideSpec = String(payload.specific_domain || "").trim();

  if (!applicantEmail || (decision !== "Approved" && decision !== "Rejected")) {
    return jsonResponse({ status: "error", code: 400, message: "Invalid applicant_email or decision." });
  }

  const lock = LockService.getScriptLock();
  if (!lock.tryLock(10000)) {
    return jsonResponse({ status: "error", code: 503, message: "Server busy, please retry." });
  }
  try {
    const reqSheet = SpreadsheetApp.openById(SHEET_REQUESTS).getSheetByName(TAB_REQUESTS);
    const reqData = reqSheet.getDataRange().getValues();
    let targetRowIdx = -1;
    let fullName = "";
    let reqTrack = "";
    let reqSpec = "";

    for (let i = 1; i < reqData.length; i++) {
      if (String(reqData[i][1]).toLowerCase().trim() === applicantEmail &&
          String(reqData[i][5]).trim() === "Pending") {
        targetRowIdx = i + 1;
        fullName = String(reqData[i][2] || "").trim();
        reqTrack = overrideDomain || String(reqData[i][3] || "").trim();
        reqSpec = overrideSpec || String(reqData[i][4] || "").trim();
        break;
      }
    }

    if (targetRowIdx === -1) {
      return jsonResponse({ status: "error", code: 404, message: "Pending request not found for " + applicantEmail });
    }

    const today = new Date();
    reqSheet.getRange(targetRowIdx, 6).setValue(decision);   // Approval_Status
    reqSheet.getRange(targetRowIdx, 7).setValue(today);      // Decision_Date
    reqSheet.getRange(targetRowIdx, 8).setValue(auditActor); // Reviewed_By

    if (decision === "Approved") {
      if (reqTrack === "Admin" || ALLOWED_MEMBER_DOMAINS.indexOf(reqTrack) === -1) {
        return jsonResponse({ status: "error", code: 400, message: "Invalid member domain." });
      }
      const memSheet = SpreadsheetApp.openById(SHEET_MEMBERS).getSheetByName(TAB_MEMBERS);
      memSheet.appendRow([
        applicantEmail,
        fullName,
        reqTrack,
        reqSpec,
        today,
        "Active",
        auditActor
      ]);

      safeSendEmail(
        applicantEmail,
        "[ZentriqSec.Community] Access Approved",
        "Welcome to ZentriqSec.Community, " + fullName + "!\n\n" +
        "Your access request has been approved.\n" +
        "Assigned Domain: " + reqTrack + "\n" +
        "Specialization: " + reqSpec + "\n\n" +
        "Sign in using the ZentriqSec Desktop Portal with your verified Google account."
      );
    }

    return jsonResponse({ status: "ok", message: "Request " + decision.toLowerCase() + " for " + applicantEmail });
  } finally {
    lock.releaseLock();
  }
}

function handleAdminUpdateMember(payload) {
  const memberEmail = String(payload.member_email || "").toLowerCase().trim();
  const newDomain = String(payload.domain || "").trim();
  const newSpec = String(payload.specific_domain || "").trim();
  const newStatus = String(payload.status || "").trim();

  if (!memberEmail || memberEmail === PRIMARY_ADMIN_EMAIL || memberEmail === RECOVERY_ADMIN_EMAIL) {
    return jsonResponse({ status: "error", code: 400, message: "Cannot modify admin accounts." });
  }
  if (newDomain && ALLOWED_MEMBER_DOMAINS.indexOf(newDomain) === -1) {
    return jsonResponse({ status: "error", code: 400, message: "Invalid domain." });
  }

  const lock = LockService.getScriptLock();
  if (!lock.tryLock(10000)) {
    return jsonResponse({ status: "error", code: 503, message: "Server busy, please retry." });
  }
  try {
    const sheet = SpreadsheetApp.openById(SHEET_MEMBERS).getSheetByName(TAB_MEMBERS);
    const data = sheet.getDataRange().getValues();
    for (let i = 1; i < data.length; i++) {
      if (String(data[i][0]).toLowerCase().trim() === memberEmail) {
        if (newDomain) sheet.getRange(i + 1, 3).setValue(newDomain);
        if (newSpec) sheet.getRange(i + 1, 4).setValue(newSpec);
        if (newStatus) sheet.getRange(i + 1, 6).setValue(newStatus);
        return jsonResponse({ status: "ok", message: "Member updated: " + memberEmail });
      }
    }
    return jsonResponse({ status: "error", code: 404, message: "Member not found." });
  } finally {
    lock.releaseLock();
  }
}

function handleAdminAddResource(payload) {
  const title = String(payload.title || "").trim();
  const track = String(payload.track || "").trim();
  const spec = String(payload.specialization || "").trim();
  const category = String(payload.category || "").trim();
  const fileName = String(payload.file_name || "").trim();
  const fileBase64 = String(payload.file_base64 || "");
  const expectedSha = String(payload.sha256_hash || "").toLowerCase().trim();

  if (!title || !track || !category || !fileName || !fileBase64 || !expectedSha) {
    return jsonResponse({ status: "error", code: 400, message: "Missing required resource fields." });
  }

  const rawBytes = Utilities.base64Decode(fileBase64);
  const actualSha = computeSha256Hex(rawBytes);
  if (actualSha !== expectedSha) {
    return jsonResponse({ status: "error", code: 400, message: "SHA-256 mismatch on resource upload." });
  }

  const blob = Utilities.newBlob(rawBytes, "application/octet-stream", fileName);
  const savedFile = DriveApp.getFolderById(RESOURCES_FOLDER_ID).createFile(blob);
  const resourceId = "RES-" + Utilities.getUuid().slice(0, 8).toUpperCase();

  const lock = LockService.getScriptLock();
  if (!lock.tryLock(10000)) {
    return jsonResponse({ status: "error", code: 503, message: "Server busy, please retry." });
  }
  try {
    const sheet = SpreadsheetApp.openById(SHEET_RESOURCES).getSheetByName(TAB_RESOURCES);
    sheet.appendRow([
      resourceId,
      new Date(),
      track,
      spec,
      category,
      title,
      savedFile.getId(),
      actualSha
    ]);
    return jsonResponse({ status: "ok", message: "Resource added.", resource_id: resourceId });
  } finally {
    lock.releaseLock();
  }
}

function handleAdminDeleteResource(payload) {
  const resourceId = String(payload.resource_id || "").trim();
  if (!resourceId) {
    return jsonResponse({ status: "error", code: 400, message: "Missing resource_id." });
  }

  const lock = LockService.getScriptLock();
  if (!lock.tryLock(10000)) {
    return jsonResponse({ status: "error", code: 503, message: "Server busy, please retry." });
  }
  try {
    const sheet = SpreadsheetApp.openById(SHEET_RESOURCES).getSheetByName(TAB_RESOURCES);
    const data = sheet.getDataRange().getValues();
    for (let i = 1; i < data.length; i++) {
      if (String(data[i][0]).trim() === resourceId) {
        const driveFileId = String(data[i][6] || "").trim();
        if (driveFileId) {
          try {
            DriveApp.getFileById(driveFileId).setTrashed(true);
          } catch (e) {
            // File may already be trashed
          }
        }
        sheet.deleteRow(i + 1);
        return jsonResponse({ status: "ok", message: "Resource deleted: " + resourceId });
      }
    }
    return jsonResponse({ status: "error", code: 404, message: "Resource not found." });
  } finally {
    lock.releaseLock();
  }
}

function handleAdminAddExamResult(payload) {
  const memberEmail = String(payload.member_email || "").toLowerCase().trim();
  const track = String(payload.track || "").trim();
  const spec = String(payload.specialization || "").trim();
  const assessmentName = String(payload.assessment_name || "").trim();
  const score = String(payload.score || "").trim();
  const status = String(payload.status || "").trim();
  const remarks = String(payload.admin_remarks || "").trim();

  if (!memberEmail || !assessmentName || !score || !status) {
    return jsonResponse({ status: "error", code: 400, message: "Missing required exam result fields." });
  }

  const lock = LockService.getScriptLock();
  if (!lock.tryLock(10000)) {
    return jsonResponse({ status: "error", code: 503, message: "Server busy, please retry." });
  }
  try {
    const sheet = SpreadsheetApp.openById(SHEET_RESULTS).getSheetByName(TAB_RESULTS);
    sheet.appendRow([
      new Date(),
      memberEmail,
      track,
      spec,
      assessmentName,
      score,
      status,
      remarks
    ]);
    return jsonResponse({ status: "ok", message: "Exam result recorded for " + memberEmail });
  } finally {
    lock.releaseLock();
  }
}

function handleAdminDownloadSubmission(payload) {
  let fileId = String(payload.drive_file_id || "").trim();
  const driveLink = String(payload.drive_link || "").trim();

  if (!fileId && driveLink) {
    const match = driveLink.match(/[-\w]{25,}/);
    if (match) fileId = match[0];
  }
  if (!fileId) {
    return jsonResponse({ status: "error", code: 400, message: "Missing drive_file_id or valid drive_link." });
  }

  const file = DriveApp.getFileById(fileId);
  const blob = file.getBlob();
  const bytes = blob.getBytes();
  const sha256 = computeSha256Hex(bytes);

  return jsonResponse({
    status: "ok",
    file_name: file.getName(),
    mime_type: blob.getContentType(),
    file_base64: Utilities.base64Encode(bytes),
    sha256_hash: sha256
  });
}

function handleAdminToggleLockdown(payload) {
  const enable = Boolean(payload.enable);
  PropertiesService.getScriptProperties().setProperty("LOCKDOWN_ACTIVE", enable ? "true" : "false");
  return jsonResponse({
    status: "ok",
    lockdown_active: enable,
    message: enable ? "Emergency Lockdown ENABLED." : "Emergency Lockdown DISABLED."
  });
}

// ============================================================================
// 6. HELPERS
// ============================================================================
function getSheetObjects(sheetId, tabName) {
  const sheet = SpreadsheetApp.openById(sheetId).getSheetByName(tabName);
  const values = sheet.getDataRange().getValues();
  if (values.length < 2) return [];
  const headers = values[0].map(h => String(h).trim());
  const rows = [];
  for (let i = 1; i < values.length; i++) {
    const obj = {};
    for (let c = 0; c < headers.length; c++) {
      obj[headers[c]] = values[i][c];
    }
    rows.push(obj);
  }
  return rows;
}

function computeSha256Hex(bytes) {
  const digest = Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, bytes);
  return digest.map(b => {
    const v = (b < 0) ? b + 256 : b;
    return ("0" + v.toString(16)).slice(-2);
  }).join("");
}

function safeSendEmail(to, subject, body) {
  try {
    if (MailApp.getRemainingDailyQuota() > 2) {
      MailApp.sendEmail(to, subject, body);
    }
  } catch (e) {
    // Do not fail request if email quota is exhausted
  }
}

function jsonResponse(obj) {
  return ContentService
    .createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}
