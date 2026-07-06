/**
 * PhiFieldLevelSecurityTest.cls
 *
 * Book Part: Part VII, Ch.65 (Health Cloud) — test case HC-09 from the
 * chapter's full test suite: "Field-level security test across 3 profiles
 * (Clinician, Care Coordinator, Billing)".
 *
 * This test enumerates a set of known-sensitive clinical fields and asserts
 * that a non-clinical profile (Billing) cannot read them, directly
 * implementing the "Field-level PHI exposure audit" AI prompt from Ch.65
 * as a runnable Apex test rather than an ad hoc agent query.
 */
@isTest
private class PhiFieldLevelSecurityTest {

    // Fields that should NEVER be visible to a non-clinical profile.
    // Extend this list to match your org's actual custom clinical fields.
    private static final Set<String> SENSITIVE_FIELDS = new Set<String>{
        'HealthCloudGA__Diagnosis__c',
        'Mental_Health_Notes__c',
        'Medication_List__c'
    };

    @TestSetup
    static void setup() {
        // Assumes 'Billing_User' and 'Clinician_User' profiles/permission sets
        // already exist in the org's metadata — this test validates
        // configuration, it does not create profiles.
        Account patient = new Account(
            Name = 'Test Patient',
            RecordTypeId = Schema.SObjectType.Account.getRecordTypeInfosByDeveloperName()
                .get('PersonAccount').getRecordTypeId()
        );
        insert patient;
    }

    @isTest
    static void testBillingProfileCannotReadClinicalFields() {
        User billingUser = createTestUser('Billing_User');

        System.runAs(billingUser) {
            Schema.DescribeSObjectResult accountDescribe = Account.SObjectType.getDescribe();
            Map<String, Schema.SObjectField> fieldMap = accountDescribe.fields.getMap();

            for (String fieldName : SENSITIVE_FIELDS) {
                if (!fieldMap.containsKey(fieldName)) {
                    continue; // field doesn't exist in this org's schema — skip
                }
                Schema.DescribeFieldResult fieldDescribe = fieldMap.get(fieldName).getDescribe();
                System.assertEquals(false, fieldDescribe.isAccessible(),
                    'Billing profile must NOT have read access to sensitive clinical field: ' + fieldName +
                    ' — this is exactly the stale-profile-access pattern from Ch.65 Field Notes ' +
                    '(a profile created for an unrelated purpose retaining PHI access).');
            }
        }
    }

    @isTest
    static void testClinicianProfileCanReadClinicalFields() {
        User clinicianUser = createTestUser('Clinician_User');

        System.runAs(clinicianUser) {
            Schema.DescribeSObjectResult accountDescribe = Account.SObjectType.getDescribe();
            Map<String, Schema.SObjectField> fieldMap = accountDescribe.fields.getMap();

            for (String fieldName : SENSITIVE_FIELDS) {
                if (!fieldMap.containsKey(fieldName)) {
                    continue;
                }
                Schema.DescribeFieldResult fieldDescribe = fieldMap.get(fieldName).getDescribe();
                System.assertEquals(true, fieldDescribe.isAccessible(),
                    'Clinician profile SHOULD have read access to clinical field: ' + fieldName +
                    ' — confirming the positive case alongside the negative Billing-profile case ' +
                    'prevents a "just lock everything down" false-positive fix.');
            }
        }
    }

    @isTest
    static void testNonCareTeamUserCannotAccessPatientRecordDirectly() {
        // Implements Ch.65 test case HC-02: direct-URL/API access attempt by
        // a user not on the patient's care team.
        User outsideUser = createTestUser('Billing_User');
        Account patient = [SELECT Id FROM Account WHERE Name = 'Test Patient' LIMIT 1];

        System.runAs(outsideUser) {
            List<Account> visiblePatients = [SELECT Id FROM Account WHERE Id = :patient.Id];
            System.assertEquals(0, visiblePatients.size(),
                'A user not on the patient\'s care team must not be able to query the patient ' +
                'record directly, even by exact Id (Ch.65 HC-02).');
        }
    }

    private static User createTestUser(String profileName) {
        Profile p = [SELECT Id FROM Profile WHERE Name = :profileName LIMIT 1];
        User u = new User(
            FirstName = 'Test',
            LastName = profileName,
            Email = profileName.toLowerCase() + '@test.aitestinghandbook.invalid',
            Username = profileName.toLowerCase() + System.currentTimeMillis() + '@test.aitestinghandbook.invalid',
            Alias = profileName.left(8),
            TimeZoneSidKey = 'America/Los_Angeles',
            LocaleSidKey = 'en_US',
            EmailEncodingKey = 'UTF-8',
            LanguageLocaleKey = 'en_US',
            ProfileId = p.Id
        );
        insert u;
        return u;
    }
}
