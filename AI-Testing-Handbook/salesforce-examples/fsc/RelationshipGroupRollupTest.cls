/**
 * RelationshipGroupRollupTest.cls
 *
 * Book Part: Part VII, Ch.62 (FSC Deep Dive) — test cases FSC-01 and FSC-02
 * from the chapter's full test suite, implemented as executable Apex tests
 * rather than illustrative table rows.
 *
 * Validates that household/relationship-group asset rollups recalculate
 * correctly after membership changes, which is the #1 real-world defect
 * pattern called out in Ch.62's Field Notes.
 */
@isTest
private class RelationshipGroupRollupTest {

    @TestSetup
    static void setup() {
        Account householdHead = new Account(Name = 'Test Household Head');
        Account householdMember = new Account(Name = 'Test Household Member');
        insert new List<Account>{ householdHead, householdMember };

        FinServ__FinancialAccount__c acct1 = new FinServ__FinancialAccount__c(
            Name = 'Checking - Head', FinServ__PrimaryOwner__c = householdHead.Id,
            FinServ__Balance__c = 10000
        );
        FinServ__FinancialAccount__c acct2 = new FinServ__FinancialAccount__c(
            Name = 'Savings - Member', FinServ__PrimaryOwner__c = householdMember.Id,
            FinServ__Balance__c = 5000
        );
        insert new List<FinServ__FinancialAccount__c>{ acct1, acct2 };

        FinServ__RelationshipGroup__c group = new FinServ__RelationshipGroup__c(
            Name = 'Test Household'
        );
        insert group;

        insert new List<FinServ__RelationshipGroupMember__c>{
            new FinServ__RelationshipGroupMember__c(
                FinServ__RelationshipGroup__c = group.Id,
                FinServ__Member__c = householdHead.Id,
                FinServ__PrimaryGroupMember__c = true
            ),
            new FinServ__RelationshipGroupMember__c(
                FinServ__RelationshipGroup__c = group.Id,
                FinServ__Member__c = householdMember.Id,
                FinServ__PrimaryGroupMember__c = false
            )
        };
    }

    @isTest
    static void testRollupIncludesAllMembersInitially() {
        FinServ__RelationshipGroup__c group = [
            SELECT Id, FinServ__TotalAssets__c FROM FinServ__RelationshipGroup__c LIMIT 1
        ];

        Test.startTest();
        // Force rollup recalculation if it's not synchronous in your org's config.
        RollupRecalculationService.recalculate(group.Id);
        Test.stopTest();

        group = [SELECT FinServ__TotalAssets__c FROM FinServ__RelationshipGroup__c WHERE Id = :group.Id];

        // Independently sum the source financial accounts to cross-check the
        // rollup, exactly as recommended in Ch.62's "Rollup integrity audit" AI prompt.
        Decimal expectedTotal = 0;
        for (FinServ__FinancialAccount__c acct : [
            SELECT FinServ__Balance__c FROM FinServ__FinancialAccount__c
            WHERE FinServ__PrimaryOwner__c IN (
                SELECT FinServ__Member__c FROM FinServ__RelationshipGroupMember__c
                WHERE FinServ__RelationshipGroup__c = :group.Id
            )
        ]) {
            expectedTotal += acct.FinServ__Balance__c;
        }

        System.assertEquals(expectedTotal, group.FinServ__TotalAssets__c,
            'Household rollup should equal the independently-computed sum of member financial accounts (Ch.62 FSC-01)');
    }

    @isTest
    static void testRollupExcludesRemovedMember() {
        FinServ__RelationshipGroup__c group = [
            SELECT Id FROM FinServ__RelationshipGroup__c LIMIT 1
        ];
        FinServ__RelationshipGroupMember__c memberToRemove = [
            SELECT Id, FinServ__Member__c FROM FinServ__RelationshipGroupMember__c
            WHERE FinServ__PrimaryGroupMember__c = false LIMIT 1
        ];

        Test.startTest();
        delete memberToRemove;
        RollupRecalculationService.recalculate(group.Id);
        Test.stopTest();

        FinServ__RelationshipGroup__c updatedGroup = [
            SELECT FinServ__TotalAssets__c FROM FinServ__RelationshipGroup__c WHERE Id = :group.Id
        ];

        Decimal remainingMemberBalance = [
            SELECT SUM(FinServ__Balance__c) total FROM FinServ__FinancialAccount__c
            WHERE FinServ__PrimaryOwner__c != :memberToRemove.FinServ__Member__c
        ][0].get('total') != null
            ? (Decimal) [SELECT SUM(FinServ__Balance__c) total FROM FinServ__FinancialAccount__c
                         WHERE FinServ__PrimaryOwner__c != :memberToRemove.FinServ__Member__c][0].get('total')
            : 0;

        System.assertEquals(remainingMemberBalance, updatedGroup.FinServ__TotalAssets__c,
            'Rollup must exclude the removed member\'s accounts after deletion (Ch.62 FSC-02) — ' +
            'this is the exact defect pattern from Ch.62 Field Notes: a batch/removal path that ' +
            'skips rollup recalculation.');
    }
}
