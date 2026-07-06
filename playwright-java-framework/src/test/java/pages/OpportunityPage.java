package pages;

import ai.LocatorHealer;
import com.microsoft.playwright.Locator;
import com.microsoft.playwright.Page;
import com.microsoft.playwright.options.AriaRole;

import java.util.List;

/**
 * Page Object for the Salesforce Opportunity record page, demonstrating the
 * self-healing locator pattern from ai.LocatorHealer. Each element is
 * described with multiple candidate strategies, ordered from most to least
 * stable, as recommended in Handbook Ch.69 ("Locator strategy prefers
 * stable attributes over brittle CSS/XPath").
 */
public class OpportunityPage {

    private final Page page;
    private final LocatorHealer healer;

    public OpportunityPage(Page page, LocatorHealer.HealingLog healingLog) {
        this.page = page;
        this.healer = new LocatorHealer(page, healingLog);
    }

    public void navigateToNew() {
        page.navigate("/lightning/o/Opportunity/new");
        stageField().waitFor();
    }

    public void setName(String name) {
        nameField().fill(name);
    }

    public void setStage(String stageValue) {
        stageField().selectOption(stageValue);
    }

    public void setAmount(String amount) {
        amountField().fill(amount);
    }

    public void clickSave() {
        saveButton().click();
    }

    public String getFieldError(String fieldLabel) {
        Locator error = page.locator(
                "[data-field-label='" + fieldLabel + "'] .slds-form-element__help");
        return error.count() > 0 ? error.textContent() : "";
    }

    // ---- Element descriptors: primary strategy first, fallbacks after ----

    private Locator nameField() {
        return healer.resolve(new LocatorHealer.ElementDescriptor("OpportunityName", List.of(
                LocatorHealer.byLabel("Opportunity Name"),
                LocatorHealer.byTestId("opportunity-name-input"),
                LocatorHealer.byCss("input[name='Name']")
        )));
    }

    private Locator stageField() {
        return healer.resolve(new LocatorHealer.ElementDescriptor("StageField", List.of(
                LocatorHealer.byLabel("Stage"),
                LocatorHealer.byTestId("stage-picklist"),
                LocatorHealer.byCss("select[name='StageName']")
        )));
    }

    private Locator amountField() {
        return healer.resolve(new LocatorHealer.ElementDescriptor("AmountField", List.of(
                LocatorHealer.byLabel("Amount"),
                LocatorHealer.byTestId("amount-input"),
                LocatorHealer.byCss("input[name='Amount']")
        )));
    }

    private Locator saveButton() {
        return healer.resolve(new LocatorHealer.ElementDescriptor("SaveButton", List.of(
                LocatorHealer.byRole(AriaRole.BUTTON, "Save"),
                LocatorHealer.byTestId("save-button"),
                LocatorHealer.byCss("button.slds-button_brand[type='submit']")
        )));
    }
}
