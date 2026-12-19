package research;

import cdm.base.datetime.AdjustableDates;
import cdm.base.datetime.AdjustableRelativeOrPeriodicDates;
import cdm.base.datetime.BusinessDayAdjustments;
import cdm.base.datetime.BusinessDayConventionEnum;
import cdm.base.datetime.functions.ExpandMissingObservationDates;
import cdm.base.math.ArithmeticOperationEnum;
import cdm.base.math.functions.RepeatNumber;
import cdm.base.math.functions.VectorOperation;
import cdm.product.common.schedule.functions.AdjustableDateUtils;
import com.rosetta.model.lib.records.Date;
import org.finos.cdm.functions.AbstractFunctionTest;
import org.junit.jupiter.api.Test;

import javax.inject.Inject;
import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;

/** Focused runtime checks for audit findings that do not require a WG decision. */
class CorrectnessCandidateRegressionTest extends AbstractFunctionTest {

    @Inject
    private RepeatNumber repeatNumber;

    @Inject
    private ExpandMissingObservationDates expandMissingObservationDates;

    @Inject
    private VectorOperation vectorOperation;

    @Test
    void repeatNumberHandlesLongInputWithoutStackOverflow() {
        assertEquals(10000, repeatNumber.evaluate(BigDecimal.ONE, 10000).size());
    }

    @Test
    void expandMissingObservationDatesHandlesLongInputWithoutStackOverflow() {
        List<Date> input = new ArrayList<>();
        LocalDate start = LocalDate.of(2020, 1, 1);
        for (int i = 0; i < 10000; i++) {
            input.add(Date.of(start.plusDays(i)));
        }

        assertEquals(10000, expandMissingObservationDates.evaluate(input).size());
    }

    @Test
    void adjustableDatesFallsBackToUnadjustedDatesWhenAdjustedDatesAreAbsent() {
        AdjustableDates dates = AdjustableDates.builder()
                .addUnadjustedDate(Date.of(2025, 1, 4))
                .setDateAdjustments(BusinessDayAdjustments.builder()
                        .setBusinessDayConvention(BusinessDayConventionEnum.FOLLOWING)
                        .build())
                .build();
        AdjustableRelativeOrPeriodicDates input = AdjustableRelativeOrPeriodicDates.builder()
                .setAdjustableDates(dates)
                .build();

        assertEquals(Arrays.asList(Date.of(2025, 1, 6)), AdjustableDateUtils.adjustDates(input));
    }

    @Test
    void vectorDivisionByZeroPropagatesFailure() {
        org.junit.jupiter.api.Assertions.assertThrows(ArithmeticException.class, () ->
                vectorOperation.evaluate(
                        ArithmeticOperationEnum.DIVIDE,
                        Arrays.asList(BigDecimal.ONE),
                        Arrays.asList(BigDecimal.ZERO)));
    }
}
