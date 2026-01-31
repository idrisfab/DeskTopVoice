# Microsoft Store Submission Checklist

Use this checklist to ensure you have everything ready before submitting to the Microsoft Store.

---

## Phase 1: Build & Package ✅

### 1.1 Build Preparation
- [ ] All code is tested and working
- [ ] Version number is updated in `build_and_package.py` (line 14)
- [ ] Assets folder contains all required icons
- [ ] `requirements.txt` is up to date

### 1.2 Create MSIX Package
- [ ] Run `python build_and_package.py`
- [ ] Build completed without errors
- [ ] `Sileti_X_X_X_X.msix` file created in project root
- [ ] File size is reasonable (~170 MB expected)

### 1.3 Local Testing
- [ ] Double-click MSIX to install
- [ ] App launches from Start Menu
- [ ] Window icon displays correctly
- [ ] System tray icon displays correctly
- [ ] Text-to-speech works
- [ ] Voice selection works
- [ ] Speed adjustment works
- [ ] Volume control works
- [ ] Global hotkey (Ctrl+Alt+S) works
- [ ] Clipboard reading works
- [ ] Playback controls work (play, pause, stop, skip)
- [ ] Settings persist after closing app
- [ ] App minimizes to tray correctly
- [ ] No crashes or errors in normal use

### 1.4 Uninstall Test
- [ ] Uninstall via Settings → Apps
- [ ] Reinstall and verify settings reset
- [ ] Uninstall again before submission

---

## Phase 2: Partner Center Setup 📝

### 2.1 Account Setup
- [ ] Microsoft Partner Center account created
- [ ] Registration fee paid ($19 individual / $99 company)
- [ ] Account approved (wait 1-3 business days if new)
- [ ] Logged into Partner Center dashboard

### 2.2 App Creation
- [ ] New app created in Partner Center
- [ ] App name reserved: "Sileti" (or your chosen name)
- [ ] Product Identity page accessed
- [ ] Publisher ID copied (format: `CN=12345678-...`)

### 2.3 Update Publisher ID
- [ ] Open `build_and_package.py` in text editor
- [ ] Update line 15 with YOUR Publisher ID from Partner Center
- [ ] Save the file
- [ ] Run `python build_and_package.py` again
- [ ] New MSIX created with correct Publisher ID
- [ ] Test install the new MSIX locally

---

## Phase 3: Store Listing Content 📄

### 3.1 Privacy Policy
- [ ] Privacy policy written (use template from `MSIX_PACKAGING_GUIDE.md`)
- [ ] Privacy policy hosted online (GitHub Pages, personal website, etc.)
- [ ] Privacy policy URL is accessible and working
- [ ] URL copied for Partner Center

### 3.2 Description & Keywords
- [ ] Short description written (max 256 characters)
- [ ] Full description written (use content from `STORE_SUBMISSION.md`)
- [ ] 7 keywords selected (see `STORE_SUBMISSION.md` for suggestions)
- [ ] All text proofread and spell-checked

### 3.3 Screenshots
- [ ] At least 1 screenshot captured (1366x768 recommended)
- [ ] Recommended: 3-5 screenshots showing different features
- [ ] Screenshots show:
  - [ ] Main window with text input
  - [ ] Voice selection dropdown
  - [ ] Playback controls
  - [ ] Settings or preferences (if applicable)
  - [ ] System tray icon (optional)
- [ ] Screenshots are clear and professional
- [ ] No personal/sensitive information visible in screenshots

### 3.4 App Icons/Logos
- [ ] 300x300 app tile icon prepared
- [ ] Optional: Promotional images created
- [ ] All images are high quality PNG files

---

## Phase 4: Partner Center Submission 🚀

### 4.1 Packages
- [ ] Navigate to Submissions → Start submission
- [ ] Go to Packages section
- [ ] Upload your `Sileti_X_X_X_X.msix` file
- [ ] Wait for upload to complete
- [ ] Package validation passed (green checkmark)
- [ ] No validation errors shown

### 4.2 Properties
- [ ] Category selected: **Productivity**
- [ ] Subcategory selected: **Office tools** (or appropriate)
- [ ] Privacy policy URL entered
- [ ] All required fields filled

### 4.3 Age Ratings
- [ ] Age rating questionnaire completed
- [ ] Rating received: **Everyone** (expected for Sileti)
- [ ] No mature content flags

### 4.4 Store Listings (English)
- [ ] Description pasted (from `STORE_SUBMISSION.md`)
- [ ] Short description added
- [ ] Keywords added (7 maximum)
- [ ] Screenshots uploaded (minimum 1, recommended 3-5)
- [ ] App tile icon uploaded (300x300)
- [ ] Release notes added (optional for first submission)

### 4.5 Notes for Certification
- [ ] Notes for testers added (copy from `STORE_SUBMISSION.md` section 1)
- [ ] Key points mentioned:
  - [ ] Requires internet connection
  - [ ] Global hotkey is Ctrl+Alt+S
  - [ ] Minimizes to system tray
  - [ ] No user accounts required

### 4.6 Pricing & Availability
- [ ] Pricing model selected: **Free** (or your choice)
- [ ] Markets selected (default: all markets, or customize)
- [ ] Visibility: **Public** (or your choice)
- [ ] Release date: **As soon as possible** (or schedule)

---

## Phase 5: Final Review & Submit ✔️

### 5.1 Pre-Submission Review
- [ ] All sections have green checkmarks
- [ ] No required fields are missing
- [ ] Privacy policy link works
- [ ] Screenshots look professional
- [ ] Description is clear and accurate
- [ ] Publisher ID matches in MSIX and Partner Center
- [ ] Version number is correct

### 5.2 Optional: Windows App Certification Kit
- [ ] Run WACK on your MSIX (see `MSIX_PACKAGING_GUIDE.md`)
- [ ] Review certification report
- [ ] Fix any errors or warnings
- [ ] Rebuild MSIX if needed
- [ ] Reupload to Partner Center if rebuilt

### 5.3 Submit
- [ ] Click "Submit to the Store" button
- [ ] Confirmation message received
- [ ] Submission ID noted for reference
- [ ] Email confirmation received

---

## Phase 6: Post-Submission 📬

### 6.1 Monitoring
- [ ] Check Partner Center dashboard daily
- [ ] Monitor certification status
- [ ] Respond to any certification notes within 7 days
- [ ] Check email for updates from Microsoft

### 6.2 Certification Timeline
- [ ] Day 1-2: Initial automated checks
- [ ] Day 2-3: Manual testing by Microsoft
- [ ] Day 3-5: Certification decision
- [ ] Expected total time: 24-48 hours (can be up to 5 days)

### 6.3 If Approved
- [ ] App goes live automatically (or on scheduled date)
- [ ] Test download from Microsoft Store
- [ ] Verify app installs correctly from Store
- [ ] Share Store link with users
- [ ] Celebrate! 🎉

### 6.4 If Rejected
- [ ] Read certification report carefully
- [ ] Fix all issues mentioned
- [ ] Rebuild MSIX with fixes
- [ ] Resubmit (no additional fee)
- [ ] Respond to any questions from certification team

---

## Common Rejection Reasons & How to Avoid

### ❌ Publisher ID Mismatch
**Solution:** Update Publisher ID in `build_and_package.py` and rebuild

### ❌ Missing Privacy Policy
**Solution:** Host privacy policy online and add URL to submission

### ❌ App Crashes on Launch
**Solution:** Test MSIX locally before submitting, ensure all assets are included

### ❌ Missing Required Assets
**Solution:** Verify Assets/ folder contains all PNG files

### ❌ Incomplete Store Listing
**Solution:** Fill out all required fields, add at least 1 screenshot

### ❌ Age Rating Issues
**Solution:** Complete age rating questionnaire accurately

---

## Quick Reference: File Locations

After running `python build_and_package.py`:

- **EXE:** `c:\OnyxDev\DeskTopVoice\dist\Sileti.exe`
- **MSIX:** `c:\OnyxDev\DeskTopVoice\Sileti_2_2_2_0.msix`
- **Assets:** `c:\OnyxDev\DeskTopVoice\dist\RELEASE 2\Assets\`
- **Build logs:** `c:\OnyxDev\DeskTopVoice\build\Sileti\`

---

## Support Resources

- **Partner Center:** https://partner.microsoft.com/dashboard
- **MSIX Documentation:** https://docs.microsoft.com/windows/msix/
- **Store Policies:** https://docs.microsoft.com/windows/uwp/publish/store-policies
- **Developer Support:** Available in Partner Center dashboard

---

## Version History Tracking

Keep track of your submissions:

| Version | Date | Status | Notes |
|---------|------|--------|-------|
| 2.2.2.0 | YYYY-MM-DD | Pending | Initial submission |
|         |            |         |                     |
|         |            |         |                     |

---

**Remember:** The certification process typically takes 24-48 hours. Be patient and respond promptly to any feedback from the certification team.

**Good luck with your submission!** 🚀
