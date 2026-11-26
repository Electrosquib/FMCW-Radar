import numpy as np

from manim import (
    Arrow, Axes, BLUE, Circle, Create, DashedLine, DOWN, FadeIn, FadeOut,
    GREEN, Indicate, LEFT, RED, Rectangle, RIGHT, Scene, Text, Transform, UP,
    ValueTracker, VGroup, VMobject, Write, YELLOW,
)


class Sigmaxxer(Scene):
    def construct(self):
        def packet(signal, position):
            preview = signal.copy().clear_updaters()
            preview.stretch_to_fit_width(1.2).stretch_to_fit_height(0.4)
            return preview.move_to(position)

        ranges = np.linspace(0, 100, 1001)
        amplitude = 0.00001 + 0.000015 * np.sin(2.7 * ranges) ** 2
        for distance, height, width in [(22, 0.49, 1.1), (61, 0.35, 1.5),
                                         (42, 0.016, 0.8), (83, 0.023, 0.9),
                                         (12, 0.0018, 0.6), (73, 0.0006, 0.6),
                                         (92, 0.00015, 0.6)]:
            amplitude += height * np.exp(-0.5 * ((ranges - distance) / width) ** 2)
        amplitude *= 0.5 / amplitude.max()

        # Illustrative chirp slope: 1 kHz of beat frequency maps to 1 m of range.
        spectrum = np.zeros(5001, dtype=complex)
        phases = np.random.default_rng(7).uniform(-np.pi, np.pi, len(ranges))
        spectrum[:len(ranges)] = amplitude * np.exp(1j * phases)
        spectrum[0] = 0
        beat = np.fft.irfft(spectrum, n=10000)
        amplitude = np.abs(np.fft.rfft(beat))[:len(ranges)]
        assert np.allclose(amplitude[1:], np.abs(spectrum[1:len(ranges)]))

        time_title = Text("FMCW beat signal before the FFT", font_size=36).to_edge(UP)
        domain = Text("TIME DOMAIN", font_size=24, color=BLUE).move_to(UP * 2.55)
        time_axes = Axes(
            x_range=[0, 0.12, 0.02], y_range=[-1.1, 1.1, 0.5],
            x_length=10.8, y_length=3.7, tips=False,
        ).shift(DOWN * 0.15)
        time_labels = VGroup(
            Text("Time (ms)", font_size=23).next_to(time_axes, DOWN, buff=0.3),
            Text("Amplitude", font_size=22).rotate(np.pi / 2).next_to(time_axes, LEFT),
        )
        waveform = VMobject(color=BLUE, stroke_width=2.5)
        waveform.set_points_as_corners([
            time_axes.c2p(i / 1000, value / max(abs(beat)))
            for i, value in enumerate(beat[:121])
        ])
        time_caption = Text("Received, dechirped signal: strong + weak returns", font_size=25)
        time_caption.to_edge(DOWN)
        self.play(Write(time_title), FadeIn(domain), Create(time_axes), FadeIn(time_labels))
        self.play(Create(waveform), FadeIn(time_caption), run_time=2)
        self.wait(2)

        fft_box = Rectangle(width=2.4, height=1.4, color=GREEN)
        fft_label = Text("FFT", font_size=38, color=GREEN)
        fft_block = VGroup(fft_box, fft_label)
        self.play(
            FadeOut(time_axes), FadeOut(time_labels), FadeOut(time_caption),
            waveform.animate.scale(0.3).move_to(LEFT * 4), FadeIn(fft_block),
        )
        feed = Arrow(waveform.get_right(), fft_box.get_left(), color=BLUE, buff=0.2)
        self.play(Create(feed))
        self.play(Transform(waveform, packet(waveform, fft_box.get_center())), run_time=1.5)
        output = Arrow(fft_box.get_right(), RIGHT * 4, color=GREEN, buff=0.2)
        spectrum_preview = VMobject(color=BLUE, stroke_width=2.5)
        spectrum_preview.set_points_as_corners([
            np.array([r / 50 - 1, a * 2, 0]) for r, a in zip(ranges, amplitude)
        ])
        self.play(Create(output), waveform.animate.move_to(RIGHT * 4), run_time=1)
        self.play(Indicate(fft_block, color=GREEN),
                  Transform(waveform, packet(spectrum_preview, waveform.get_center())), run_time=1.5)
        self.wait(0.5)
        self.play(
            Transform(domain, Text("FREQUENCY DOMAIN", font_size=24, color=BLUE).move_to(UP * 2.45)),
            VGroup(feed, output, fft_block).animate.scale(0.4).move_to(UP * 1.95),
        )

        title = Text("Strong returns limit the gain", font_size=36).to_edge(UP)
        caption = Text("A range profile with strong and weak returns", font_size=25)
        caption.to_edge(DOWN)
        axes = Axes(
            x_range=[0, 100, 20], y_range=[0, 1.1, 0.25],
            x_length=10.8, y_length=4.3, tips=False,
            axis_config={"include_numbers": False},
        ).shift(DOWN * 0.35)
        x_label = Text("Range (m)", font_size=23).next_to(axes, DOWN, buff=0.3)
        y_label = Text("Amplitude", font_size=22).rotate(np.pi / 2)
        y_label.next_to(axes, LEFT, buff=0.25)
        ticks = VGroup(*[
            Text(str(r), font_size=17).next_to(axes.c2p(r, 0), DOWN, buff=0.1)
            for r in range(0, 101, 20)
        ])
        full_scale = DashedLine(axes.c2p(0, 1), axes.c2p(100, 1), color=RED)
        full_scale_label = Text("ADC full scale", font_size=23, color=RED)
        full_scale_label.next_to(full_scale, UP, buff=0.12).align_to(full_scale, RIGHT)

        gain = ValueTracker(1)

        def profile():
            curve = VMobject(color=BLUE, stroke_width=2.5)
            curve.set_points_as_corners([
                axes.c2p(r, a * gain.get_value()) for r, a in zip(ranges, amplitude)
            ])
            return curve

        curve = waveform
        gain_label = Text("Gain: 1x", font_size=26).move_to(LEFT * 4.4 + UP * 2.45)
        self.play(Transform(time_title, title), Create(axes), FadeIn(VGroup(x_label, y_label, ticks)),
                  Transform(curve, profile()), run_time=2)
        self.remove(time_title)
        self.add(title)
        self.play(FadeOut(VGroup(feed, output, fft_block)))
        fft_block.scale(2.5).move_to(np.zeros(3))
        feed = Arrow(LEFT * 2.3, fft_box.get_left(), color=BLUE, buff=0.2)
        output = Arrow(fft_box.get_right(), RIGHT * 4, color=GREEN, buff=0.2)
        self.play(Create(full_scale), FadeIn(full_scale_label), FadeIn(gain_label))
        self.play(FadeIn(caption))
        self.wait(2)

        self.play(Transform(caption, Text("Increasing gain...", font_size=25).to_edge(DOWN)))
        curve.add_updater(lambda mob: mob.become(profile()))
        self.play(
            gain.animate.set_value(2),
            Transform(gain_label, Text("Gain: 2x", font_size=26).move_to(gain_label)),
            run_time=3,
        )
        curve.clear_updaters()
        peak = axes.c2p(ranges[amplitude.argmax()], 1)
        limit_marker = Circle(radius=0.15, color=RED).move_to(peak)
        self.play(Create(limit_marker), Indicate(full_scale, color=RED))
        self.play(Transform(caption, Text(
            "Gain stops here: the strongest return reaches full scale",
            font_size=25, color=RED,
        ).to_edge(DOWN)))
        self.wait(2)

        highlights = VGroup()
        for distance in [42, 83]:
            index = np.argmin(abs(ranges - distance))
            point = axes.c2p(distance, amplitude[index] * 2)
            ring = Circle(radius=0.17, color=YELLOW).move_to(point)
            label = Text("Weak return", font_size=23, color=YELLOW)
            label.move_to(axes.c2p(distance, 0.38))
            arrow = Arrow(label.get_bottom(), point + UP * 0.19,
                          buff=0.08, color=YELLOW, stroke_width=2)
            highlights.add(ring, label, arrow)
        self.play(FadeIn(highlights))
        self.play(Transform(caption, Text(
            "Weak returns are still below 7% of full scale",
            font_size=25, color=YELLOW,
        ).to_edge(DOWN)))
        self.wait(3)

        self.play(
            FadeOut(highlights), FadeOut(limit_marker),
            Transform(title, Text("Keep only the strong returns", font_size=36).to_edge(UP)),
            Transform(caption, Text("Place frequency masks over the strong returns", font_size=25).to_edge(DOWN)),
        )
        masks = VGroup()
        keep = np.zeros(len(ranges), dtype=bool)
        for center in [22, 61]:
            keep |= abs(ranges - center) <= 8
            mask = Rectangle(
                width=axes.c2p(16, 0)[0] - axes.c2p(0, 0)[0],
                height=axes.c2p(0, 1.1)[1] - axes.c2p(0, 0)[1],
                color=GREEN, fill_color=GREEN, fill_opacity=0.2, stroke_width=2,
            ).move_to(axes.c2p(center, 0.55))
            masks.add(mask)
        self.play(Create(masks), run_time=2)
        self.wait(2)
        curve.clear_updaters()
        strong_only = VMobject(color=BLUE, stroke_width=2.5)
        masked_amplitude = np.where(keep, amplitude * gain.get_value(), 0)
        assert np.all(masked_amplitude[~keep] == 0)
        strong_only.set_points_as_corners([
            axes.c2p(r, a) for r, a in zip(ranges, masked_amplitude)
        ])
        self.play(
            Transform(curve, strong_only),
            Transform(caption, Text("Set every bin outside the masks to zero", font_size=25).to_edge(DOWN)),
            run_time=3,
        )
        self.play(Transform(caption, Text(
            "Only strong returns remain in the frequency domain",
            font_size=25, color=GREEN,
        ).to_edge(DOWN)))
        self.wait(4)

        saved_thumbnail = packet(curve, RIGHT * 5 + UP * 2.5).set_color(GREEN)
        saved_tag = Text("Saved strong returns", font_size=15, color=GREEN).next_to(saved_thumbnail, DOWN, buff=0.08)
        stored_copy = curve.copy()
        self.play(Transform(stored_copy, saved_thumbnail), FadeIn(saved_tag))
        saved_thumbnail = stored_copy

        # Preserve complex FFT bins: magnitude alone cannot reconstruct phase.
        saved_strong = np.zeros_like(spectrum)
        saved_strong[:len(ranges)] = np.where(keep, spectrum[:len(ranges)] * 2, 0)
        reference_peak = np.max(np.abs(beat * 2))
        original = beat * 2 / reference_peak
        strong_time = np.fft.irfft(saved_strong, n=len(beat)) / reference_peak
        # Model a fixed cancellation-path phase error, then compensate it.
        phase_offset = np.pi / 6
        ifft_time = np.fft.irfft(saved_strong * np.exp(-1j * phase_offset), n=len(beat)) / reference_peak
        inverted = -ifft_time
        cancellation = np.fft.irfft(
            np.fft.rfft(inverted) * np.exp(1j * phase_offset), n=len(beat),
        )
        weak_time = original + cancellation
        assert np.allclose(cancellation, -strong_time, atol=1e-12)
        weak_spectrum = np.fft.rfft(weak_time) * reference_peak
        assert np.allclose(weak_spectrum[:len(ranges)][keep], 0, atol=1e-12)
        baseband_gain = 1 / np.max(np.abs(weak_time))
        amplified_time = weak_time * baseband_gain
        assert np.isclose(np.max(np.abs(amplified_time)), 1)
        weak_profile = np.abs(np.fft.rfft(amplified_time) * reference_peak)[:len(ranges)]
        # The final plot deliberately retains separate gains for the two passes.
        combined = masked_amplitude + weak_profile
        assert np.allclose(combined[keep], masked_amplitude[keep])
        window_start = int(np.clip(np.argmax(abs(weak_time)) - 60, 0, len(beat) - 121))

        def heading(message):
            return Text(message, font_size=34).to_edge(UP)

        def note(message, color=BLUE):
            return Text(message, font_size=24, color=color).to_edge(DOWN)

        def trace(values, color=BLUE):
            result = VMobject(color=color, stroke_width=2.5)
            result.set_points_as_corners([
                time_axes.c2p(i / 1000, value)
                for i, value in enumerate(values[window_start:window_start + 121])
            ])
            return result

        def block(label, position, color=GREEN):
            box = Rectangle(width=2.45, height=1.2, color=color).move_to(position)
            text = Text(label, font_size=23, color=color).move_to(box)
            if text.width > box.width - 0.25:
                text.scale_to_fit_width(box.width - 0.25)
            return VGroup(box, text)

        self.play(
            FadeOut(VGroup(axes, x_label, y_label, ticks, full_scale, full_scale_label,
                           masks, gain_label)),
            Transform(title, heading("Build the strong-return cancellation signal")),
            Transform(caption, note("Keep the complex FFT bins, including their phase")),
        )
        chain = VGroup(
            block("IFFT", LEFT * 4),
            block("Inverter (-1)", np.zeros(3)),
            block("Fixed phase +30°", RIGHT * 4),
        ).shift(UP * 0.8)
        links = VGroup(*[
            Arrow(chain[i].get_right(), chain[i + 1].get_left(), buff=0.12, color=GREEN)
            for i in range(2)
        ])
        self.play(FadeIn(chain), Create(links), Transform(domain, Text(
            "FREQUENCY DOMAIN  →  TIME DOMAIN", font_size=23, color=BLUE,
        ).move_to(UP * 2.45)))
        stage_wave = curve
        self.play(Transform(stage_wave, packet(stage_wave, LEFT * 4 + DOWN * 1.1)), run_time=1.5)
        self.play(Indicate(chain[0]), Transform(stage_wave, packet(trace(ifft_time, GREEN), LEFT * 4 + DOWN * 1.1)),
                  Transform(caption, note(
            "IFFT reconstructs the strong returns; path offset is -30°",
        )), run_time=1.5)
        self.wait(2)
        self.play(stage_wave.animate.move_to(DOWN * 1.1), run_time=1.5)
        self.play(Indicate(chain[1]), Transform(
            stage_wave, packet(trace(inverted, YELLOW), DOWN * 1.1),
        ), Transform(caption, note("Invert the reconstructed waveform", YELLOW)), run_time=1.5)
        self.wait(2)
        self.play(stage_wave.animate.move_to(RIGHT * 4 + DOWN * 1.1), run_time=1.5)
        self.play(Indicate(chain[2]), Transform(
            stage_wave, packet(trace(cancellation, GREEN), RIGHT * 4 + DOWN * 1.1),
        ), Transform(caption, note("Fixed phase shift aligns the cancellation path", GREEN)), run_time=1.5)
        self.wait(2)
        self.play(FadeOut(VGroup(chain, links)),
                  Transform(title, heading("Sum with the original time-domain signal")),
                  Transform(domain, Text("TIME DOMAIN", font_size=24, color=BLUE).move_to(UP * 2.45)))

        original_trace = trace(original)
        cancel_trace = stage_wave
        original_tag = Text("Original: strong + weak", font_size=21, color=BLUE).move_to(LEFT * 3 + UP * 1.95)
        cancel_tag = Text("Cancellation: inverted strong", font_size=21, color=GREEN).move_to(RIGHT * 2.5 + UP * 1.95)
        self.play(Create(time_axes), FadeIn(time_labels), Create(original_trace), FadeIn(original_tag))
        sum_node = VGroup(Circle(radius=0.25, color=GREEN), Text("+", font_size=26, color=GREEN))
        sum_node.move_to(RIGHT * 5.8 + UP * 1.95)
        self.play(FadeIn(sum_node), cancel_trace.animate.move_to(sum_node), run_time=1.5)
        self.play(Transform(cancel_trace, trace(cancellation, GREEN)), FadeIn(cancel_tag), Transform(caption, note(
            "Original + matched cancellation = weak returns", GREEN,
        )), run_time=2)
        self.wait(3)
        self.play(
            Transform(original_trace, trace(weak_time, YELLOW)),
            Transform(cancel_trace, trace(np.zeros_like(weak_time), GREEN)),
            FadeOut(VGroup(original_tag, cancel_tag, sum_node)),
            Transform(title, heading("Strong returns destructively interfere")),
            Transform(caption, note("Strong components cancel to zero; weak returns remain", YELLOW)),
            run_time=3,
        )
        self.play(FadeOut(cancel_trace))
        self.wait(3)

        positive_limit = DashedLine(time_axes.c2p(0, 1), time_axes.c2p(0.12, 1), color=RED)
        negative_limit = DashedLine(time_axes.c2p(0, -1), time_axes.c2p(0.12, -1), color=RED)
        adc_tag = Text("ADC full scale: ±1", font_size=21, color=RED)
        adc_tag.next_to(positive_limit, UP, buff=0.1).align_to(positive_limit, RIGHT)
        amp = block("Baseband amplifier", LEFT * 4.3 + UP * 2.45, YELLOW).scale(0.8)
        self.play(
            Transform(title, heading("Use the recovered ADC headroom")), FadeIn(amp),
            Create(positive_limit), Create(negative_limit), FadeIn(adc_tag),
            Transform(caption, note("Amplify the weak-only signal before the ADC", YELLOW)),
        )
        self.play(Indicate(amp, color=YELLOW),
                  Transform(original_trace, trace(amplified_time, YELLOW)), run_time=3)
        self.play(Transform(caption, note(
            f"Extra baseband gain: {baseband_gain:.1f}x — peak reaches full scale", YELLOW,
        )))
        self.wait(3)

        self.play(
            FadeOut(VGroup(time_axes, time_labels, positive_limit, negative_limit, adc_tag, amp)),
            original_trace.animate.scale(0.3).move_to(LEFT * 4),
            Transform(title, heading("FFT the amplified weak returns")),
            FadeIn(fft_block), Transform(caption, note("A second FFT recovers their range profile", YELLOW)),
        )
        self.play(Create(feed))
        self.play(Transform(original_trace, packet(original_trace, fft_box.get_center())), run_time=1.5)
        weak_fft_preview = VMobject(color=YELLOW, stroke_width=2.5)
        weak_fft_preview.set_points_as_corners([
            np.array([r / 50 - 1, a, 0]) for r, a in zip(ranges, weak_profile)
        ])
        self.play(Create(output), original_trace.animate.move_to(RIGHT * 4), run_time=1)
        self.play(Transform(original_trace, packet(weak_fft_preview, original_trace.get_center())),
                  Indicate(fft_block, color=YELLOW), run_time=1.5)
        self.wait(1)
        self.play(VGroup(fft_block, feed, output).animate.scale(0.4).move_to(UP * 1.95), Transform(domain, Text(
            "FREQUENCY DOMAIN", font_size=24, color=BLUE,
        ).move_to(UP * 2.45)))

        # Both profiles share one display scale so the strong pass is unchanged.
        display_max = max(1.1, float(combined.max()) * 1.18)
        result_axes = Axes(
            x_range=[0, 100, 20], y_range=[0, display_max, display_max / 4],
            x_length=10.8, y_length=4.3, tips=False,
        ).shift(DOWN * 0.35)
        result_labels = VGroup(
            Text("Range (m)", font_size=23).next_to(result_axes, DOWN, buff=0.3),
            Text("Amplitude (separate gains)", font_size=20).rotate(np.pi / 2).next_to(result_axes, LEFT),
        )

        def range_trace(values, color):
            line = VMobject(color=color, stroke_width=3)
            line.set_points_as_corners([result_axes.c2p(r, a) for r, a in zip(ranges, values)])
            return line

        weak_result = original_trace
        saved_result = saved_thumbnail.copy()
        self.play(Create(result_axes), FadeIn(result_labels), Transform(weak_result, range_trace(weak_profile, YELLOW)),
                  Transform(caption, note("Weak returns now use more of the ADC range", YELLOW)), run_time=2)
        self.play(FadeOut(VGroup(fft_block, feed, output)))
        self.wait(2)
        self.play(
            Transform(saved_result, range_trace(masked_amplitude, GREEN)),
            Transform(title, heading("Combine with the saved strong-return profile")),
            Transform(caption, note("Saved strong returns + amplified weak returns", GREEN)),
        )
        self.wait(3)
        final_result = range_trace(combined, BLUE)
        self.play(Transform(weak_result, final_result), FadeOut(saved_result))
        benefit = Text("Direct conversion: most receiver gain is at baseband", font_size=25, color=GREEN)
        benefit.move_to(UP * 1.95)
        model_note = Text("Ideal matching • noise is amplified too • separate gain scales", font_size=18)
        model_note.next_to(caption, UP, buff=0.12)
        self.play(
            Transform(title, Text("More weak-return gain without strong-return clipping", font_size=29).to_edge(UP)),
            FadeIn(benefit),
            Transform(caption, note("Cancel strong returns before the high-gain baseband stage", GREEN)),
            FadeIn(model_note),
        )
        self.wait(5)

        # Each pass uses the previous residual, not the original signal again.
        residual = spectrum.copy() * 2
        recovered = saved_strong.copy()
        residual -= recovered
        cumulative_keep = keep.copy()
        pass_details = []
        for pass_number in range(2, 6):
            residual_time = np.fft.irfft(residual, n=len(beat)) / reference_peak
            pass_gain = 1 / np.max(np.abs(residual_time))
            measured = np.fft.rfft(residual_time * pass_gain) * reference_peak
            magnitudes = abs(measured[:len(ranges)])
            peaks = np.where(
                (magnitudes[1:-1] > magnitudes[:-2])
                & (magnitudes[1:-1] >= magnitudes[2:])
                & (magnitudes[1:-1] >= 0.6 * magnitudes.max())
            )[0] + 1
            pass_keep = np.zeros(len(ranges), dtype=bool)
            for index in peaks:
                pass_keep |= abs(ranges - ranges[index]) <= 4
            pass_keep &= ~cumulative_keep
            selected = np.zeros_like(residual)
            selected[:len(ranges)] = np.where(pass_keep, measured[:len(ranges)] / pass_gain, 0)
            recovered += selected
            residual -= selected
            cumulative_keep |= pass_keep
            assert np.allclose(recovered + residual, spectrum * 2, atol=1e-12)
            assert np.allclose(residual[:len(ranges)][cumulative_keep], 0, atol=1e-12)
            pass_details.append((pass_number, pass_gain, peaks, abs(recovered[:len(ranges)]),
                                 residual_time, magnitudes))
        assert all(cumulative_keep[np.argmin(abs(ranges - r))] for r in [12, 22, 42, 61, 73, 83, 92])

        self.play(
            VGroup(result_axes, result_labels, weak_result).animate.scale(0.5).move_to(DOWN * 1.65),
            FadeOut(VGroup(benefit, model_note, saved_thumbnail, saved_tag)),
            Transform(title, heading("Repeat on the remaining signal")),
            Transform(caption, note("Cancel → amplify → FFT → save → repeat", GREEN)),
        )
        loop_blocks = VGroup(*[
            block(label, np.array([x, 1.25, 0]), color).scale(0.82)
            for label, x, color in [
                ("Cancel saved", -4.8, GREEN), ("Baseband gain", -1.6, YELLOW),
                ("FFT", 1.6, BLUE), ("Save new peaks", 4.8, GREEN),
            ]
        ])
        loop_arrows = VGroup(*[
            Arrow(loop_blocks[i].get_right(), loop_blocks[i + 1].get_left(), buff=0.1, color=GREEN)
            for i in range(3)
        ])
        feedback = VGroup(
            Arrow(loop_blocks[-1].get_bottom(), np.array([4.8, 0, 0]), buff=0.05, color=GREEN),
            Arrow(np.array([4.8, 0, 0]), np.array([-4.8, 0, 0]), buff=0, color=GREEN),
            Arrow(np.array([-4.8, 0, 0]), loop_blocks[0].get_bottom(), buff=0.05, color=GREEN),
        )
        feedback_label = Text("Subtract the saved components from the original", font_size=20, color=GREEN)
        feedback_label.move_to(DOWN * 0.3)
        self.play(FadeIn(loop_blocks), Create(loop_arrows), Create(feedback), FadeIn(feedback_label))
        self.wait(2)

        detail_axes = Axes(
            x_range=[0, 100, 20], y_range=[-80, 5, 20],
            x_length=10.8, y_length=2.2, tips=False,
            axis_config={"include_numbers": False},
        ).move_to(DOWN * 1.65)
        detail_labels = VGroup(
            Text("Range (m)", font_size=20).next_to(detail_axes, DOWN, buff=0.15),
            Text("dB relative to strongest return", font_size=17).rotate(np.pi / 2).next_to(detail_axes, LEFT, buff=0.7),
            *[Text(str(db), font_size=15).next_to(detail_axes.c2p(0, db), LEFT, buff=0.1)
              for db in [-80, -60, -40, -20, 0]],
        )

        def detailed_trace(values):
            db_values = np.maximum(20 * np.log10(np.maximum(values, 1e-12)), -80)
            line = VMobject(color=BLUE, stroke_width=2.5)
            line.set_points_as_corners([detail_axes.c2p(r, db) for r, db in zip(ranges, db_values)])
            return line

        detail_curve = weak_result
        self.play(Transform(result_axes, detail_axes), Transform(result_labels, detail_labels),
                  Transform(detail_curve, detailed_trace(pass_details[0][3])), run_time=2)
        for pass_number, pass_gain, peaks, recovered_profile, residual_time, magnitudes in pass_details[1:]:
            distances = ", ".join(f"{ranges[index]:.0f} m" for index in peaks)
            self.play(
                Transform(title, heading(f"Pass {pass_number}: reveal weaker returns")),
                Transform(caption, note(f"Save returns at {distances} • baseband gain {pass_gain:.0f}x", YELLOW)),
            )
            moving_signal = packet(trace(residual_time, YELLOW), loop_blocks[0].get_center())
            moving_signal.stretch_to_fit_height(0.15)
            self.play(FadeIn(moving_signal), Indicate(loop_blocks[0], color=GREEN), run_time=0.6)
            frequency_packet = VMobject(color=BLUE, stroke_width=2.5)
            frequency_packet.set_points_as_corners([
                np.array([r / 50 - 1, a, 0]) for r, a in zip(ranges, magnitudes)
            ])
            for index, item in enumerate(loop_blocks[1:], start=1):
                self.play(moving_signal.animate.move_to(item.get_center() + DOWN * 0.8), run_time=0.8)
                processed = frequency_packet if index >= 2 else trace(residual_time * pass_gain, YELLOW)
                self.play(Indicate(item, color=YELLOW), Transform(
                    moving_signal, packet(processed, item.get_center() + DOWN * 0.8),
                ), run_time=0.8)
            self.play(Transform(detail_curve, detailed_trace(recovered_profile)),
                      FadeOut(moving_signal), run_time=1.5)
            self.wait(1.5)

        peak_marks = VGroup()
        for distance in [12, 22, 42, 61, 73, 83, 92]:
            index = np.argmin(abs(ranges - distance))
            level = max(20 * np.log10(abs(recovered[index])), -80)
            marker = Circle(radius=0.075, color=YELLOW).move_to(detail_axes.c2p(distance, level))
            peak_marks.add(marker, Text(f"{distance} m", font_size=14, color=YELLOW).next_to(marker, UP, buff=0.04))
        self.play(
            Transform(title, heading("A detailed profile, including very weak returns")),
            Transform(caption, note("Saved passes are corrected for gain before combining", GREEN)),
            FadeIn(peak_marks),
        )
        self.wait(3)
        self.play(Transform(feedback_label, Text(
            "Stop at the noise / calibration limit • ideal matched cancellation",
            font_size=19, color=YELLOW,
        ).move_to(feedback_label)))
        self.wait(5)

        # Illustrative ADC comparison; both paths use the same 8-bit converter.
        def digitize(values):
            return np.clip(np.round(values * 128), -128, 127) / 128

        # Baseline is the initial FFT of the uncancelled time-domain capture.
        original_capture = np.fft.rfft(digitize(original)) * reference_peak
        enhanced_capture = np.zeros_like(spectrum)
        enhanced_capture[:len(ranges)] = np.where(keep, original_capture[:len(ranges)], 0)
        captured_bins = keep.copy()
        for _, pass_gain, peaks, _, residual_time, _ in pass_details:
            selected_bins = np.zeros(len(ranges), dtype=bool)
            for index in peaks:
                selected_bins |= abs(ranges - ranges[index]) <= 4
            selected_bins &= ~captured_bins
            capture = np.fft.rfft(digitize(residual_time * pass_gain)) * reference_peak / pass_gain
            enhanced_capture[:len(ranges)] += np.where(selected_bins, capture[:len(ranges)], 0)
            captured_bins |= selected_bins
        assert np.allclose(enhanced_capture[:len(ranges)][keep], original_capture[:len(ranges)][keep])

        comparison_axes = [Axes(
            x_range=[0, 100, 20], y_range=[-80, 5, 20],
            x_length=10.8, y_length=1.8, tips=False,
        ).move_to(UP * height) for height in [0.95, -1.5]]
        comparison_labels = VGroup(*[
            Text(str(db), font_size=15).next_to(chart.c2p(0, db), LEFT, buff=0.1)
            for chart in comparison_axes for db in [-80, -40, 0]
        ], Text("Range (m)", font_size=21).next_to(comparison_axes[1], DOWN, buff=0.2))

        def comparison_trace(chart, values, color):
            levels = np.maximum(20 * np.log10(np.maximum(abs(values[:len(ranges)]), 1e-12)), -80)
            line = VMobject(color=color, stroke_width=2)
            return line.set_points_as_corners([chart.c2p(r, level) for r, level in zip(ranges, levels)])

        original_line = comparison_trace(comparison_axes[0], original_capture, BLUE)
        enhanced_line = comparison_trace(comparison_axes[1], enhanced_capture, GREEN)
        self.play(
            FadeOut(VGroup(loop_blocks, loop_arrows, feedback, feedback_label, peak_marks)),
            Transform(title, heading("Initial FFT versus recursion-enhanced profile")),
            Transform(domain, Text("Same 8-bit ADC • same gain-corrected dB scale", font_size=23, color=BLUE).move_to(UP * 2.45)),
            Transform(result_axes, comparison_axes[1]), Transform(result_labels, comparison_labels),
            Transform(detail_curve, enhanced_line), Create(comparison_axes[0]), Create(original_line),
            Transform(caption, note("Repeated captures reveal returns buried in ADC quantization noise", GREEN)),
            run_time=2,
        )
        comparison_tags = VGroup(
            Text("Original: initial FFT, no analog cancellation", font_size=21, color=BLUE).move_to(LEFT * 2.5 + UP * 2.05),
            Text("Enhanced: recursive cancellation, five stages", font_size=21, color=GREEN).move_to(LEFT * 2.5 + DOWN * 0.4),
        )
        self.play(FadeIn(comparison_tags))
        weak_markers = VGroup()
        for distance in [12, 73, 92]:
            index = np.argmin(abs(ranges - distance))
            level = max(20 * np.log10(max(abs(enhanced_capture[index]), 1e-12)), -80)
            weak_markers.add(Circle(radius=0.1, color=YELLOW).move_to(comparison_axes[1].c2p(distance, level)))
        self.play(Create(weak_markers))
        self.play(Transform(caption, Text(
            "Ideal cancellation • illustrative ADC model • analog noise still limits detection",
            font_size=20, color=YELLOW,
        ).to_edge(DOWN)))
        self.wait(6)

        # Independent runs share a coherent scene; cancellation remains ideal.
        rng = np.random.default_rng(23)
        truth = spectrum[:len(ranges)] * 2
        stage_masks = [keep.copy()]
        occupied = keep.copy()
        for _, _, peaks, _, _, _ in pass_details:
            selected = np.zeros(len(ranges), dtype=bool)
            for index in peaks:
                selected |= abs(ranges - ranges[index]) <= 4
            selected &= ~occupied
            stage_masks.append(selected)
            occupied |= selected
        stage_gains = [1.0] + [item[1] for item in pass_details]
        noise_sigma, noise_limit = 0.0004, 1.0
        recorded_runs, recorded_stages = [], []
        for phase in np.linspace(-0.3, 0.3, 5):
            residual = truth.copy()
            saved = np.zeros_like(truth)
            saved_bins = np.zeros(len(ranges), dtype=bool)
            for i, (stage_gain, stage_mask) in enumerate(zip(stage_gains, stage_masks), start=1):
                noise = noise_sigma * (rng.normal(size=len(ranges)) + 1j * rng.normal(size=len(ranges))) / np.sqrt(2)
                observed = (residual + noise) * stage_gain * np.exp(1j * phase)
                # Correct gain and reference phase before combining complex I/Q.
                aligned = observed / stage_gain * np.exp(-1j * phase)
                noise_level = np.sqrt(np.mean(abs(noise * stage_gain) ** 2))
                if noise_level >= noise_limit or i == len(stage_gains):
                    recorded_runs.append(saved + np.where(saved_bins, 0, aligned))
                    recorded_stages.append(i)
                    break
                saved += np.where(stage_mask, aligned, 0)
                residual -= np.where(stage_mask, truth, 0)
                saved_bins |= stage_mask
        recorded_runs = np.asarray(recorded_runs)
        averaged_profile = recorded_runs.mean(axis=0)
        single_noise_power = np.mean(abs(recorded_runs - truth) ** 2)
        averaged_noise_power = np.mean(abs(averaged_profile - truth) ** 2)
        snr_gain_db = 10 * np.log10(single_noise_power / averaged_noise_power)
        ideal_gain_db = 10 * np.log10(5)
        assert recorded_stages == [5] * 5
        assert 6 < snr_gain_db < 8
        assert np.allclose(averaged_profile - truth, (recorded_runs - truth).mean(axis=0))

        run_cards = VGroup(*[
            block(f"Run {run + 1}\nrecord i = {stage}", np.array([x, 1.2, 0]), GREEN)
            for run, (x, stage) in enumerate(zip(np.linspace(-5.2, 5.2, 5), recorded_stages))
        ])
        lower_labels = VGroup(
            Text("Range (m)", font_size=21).next_to(comparison_axes[1], DOWN, buff=0.2),
            *[Text(str(db), font_size=15).next_to(comparison_axes[1].c2p(0, db), LEFT, buff=0.1)
              for db in [-80, -40, 0]],
        )
        self.play(
            FadeOut(VGroup(comparison_axes[0], original_line, comparison_tags, weak_markers)),
            Transform(title, heading("Repeat the entire process five times")),
            Transform(domain, Text("Record stage i when noise crosses the chosen threshold", font_size=23, color=BLUE).move_to(UP * 2.45)),
            Transform(result_labels, lower_labels),
        )
        for run, card in enumerate(run_cards):
            self.play(FadeIn(card), Transform(detail_curve, comparison_trace(
                comparison_axes[1], recorded_runs[run], GREEN,
            )), Transform(caption, note(
                f"Run {run + 1}/5: noise becomes high at i = {recorded_stages[run]}; save complex I/Q", YELLOW,
            )), run_time=1.2)
            self.wait(0.5)

        averaging_block = VGroup(
            Rectangle(width=4, height=0.65, color=GREEN),
            Text("Average phase-aligned complex I/Q", font_size=21, color=GREEN).scale_to_fit_width(3.6),
        )
        self.play(FadeIn(averaging_block), Transform(title, heading("Coherently average the five recorded runs")),
                  Transform(domain, Text("Correct gain and phase → average I/Q → take magnitude", font_size=23, color=BLUE).move_to(UP * 2.45)))
        packets = VGroup(*[
            packet(comparison_trace(comparison_axes[1], capture, GREEN), card.get_bottom() + DOWN * 0.2)
            for capture, card in zip(recorded_runs, run_cards)
        ])
        self.play(FadeIn(packets))
        self.play(*[preview.animate.scale(0.2).move_to(averaging_block) for preview in packets], run_time=2)
        self.play(FadeOut(packets), Indicate(averaging_block, color=GREEN),
                  Transform(detail_curve, comparison_trace(comparison_axes[1], averaged_profile, GREEN)),
                  Transform(caption, note(f"Measured SNR improvement: +{snr_gain_db:.1f} dB • ideal five-run gain: +{ideal_gain_db:.1f} dB", GREEN)),
                  run_time=2)
        self.wait(3)

        final_axes = Axes(x_range=[0, 100, 20], y_range=[-80, 5, 20],
                          x_length=10.8, y_length=4.2, tips=False).shift(DOWN * 0.35)
        final_labels = VGroup(
            Text("Range (m)", font_size=23).next_to(final_axes, DOWN, buff=0.1),
            Text("dB relative to strongest return", font_size=19).rotate(np.pi / 2).next_to(final_axes, LEFT, buff=0.7),
            *[Text(str(db), font_size=16).next_to(final_axes.c2p(0, db), LEFT, buff=0.1)
              for db in [-80, -60, -40, -20, 0]],
        )
        self.play(
            FadeOut(VGroup(run_cards, averaging_block)),
            Transform(result_axes, final_axes), Transform(result_labels, final_labels),
            Transform(detail_curve, comparison_trace(final_axes, averaged_profile, GREEN)),
            Transform(title, heading("Fully enhanced range profile")),
            Transform(domain, Text(f"Five complete runs • coherent average • SNR +{snr_gain_db:.1f} dB", font_size=24, color=GREEN).move_to(UP * 2.45)),
            Transform(caption, note("Weak returns remain; independent noise averages down", GREEN)),
            run_time=2,
        )
        noise_before_db = 10 * np.log10(single_noise_power)
        noise_after_db = 10 * np.log10(averaged_noise_power)
        noise_line = DashedLine(final_axes.c2p(0, noise_before_db), final_axes.c2p(100, noise_before_db), color=YELLOW)
        self.play(Create(noise_line))
        self.play(Transform(noise_line, DashedLine(
            final_axes.c2p(0, noise_after_db), final_axes.c2p(100, noise_after_db), color=GREEN,
        )), run_time=2)
        assumption = Text("Illustrative noise threshold • independent noise • ideal cancellation and phase alignment", font_size=17)
        assumption.next_to(caption, UP, buff=0.03)
        self.play(FadeIn(assumption))
        self.wait(6)

        law_axes = Axes(x_range=[1, 10, 1], y_range=[-40, 2, 10],
                        x_length=10.8, y_length=2.8, tips=False).move_to(DOWN * 1.05)
        law_labels = VGroup(
            Text("Distance / reference distance", font_size=21).next_to(law_axes, DOWN, buff=0.15),
            Text("Received power (dB)", font_size=19).rotate(np.pi / 2).next_to(law_axes, LEFT, buff=0.6),
            *[Text(str(db), font_size=16).next_to(law_axes.c2p(1, db), LEFT, buff=0.1)
              for db in [-40, -20, 0]],
        )
        passive = law_axes.plot(lambda r: -20 * np.log10(r), x_range=[1, 10], color=BLUE)
        active = law_axes.plot(lambda r: -40 * np.log10(r), x_range=[1, 10], color=GREEN)
        paths = VGroup(
            Text("Eye / passive: one-way light → power ∝ 1/r²", font_size=25, color=BLUE).move_to(UP * 1.9),
            Text("Radar / active: outbound × return → power ∝ 1/r⁴", font_size=25, color=GREEN).move_to(UP * 1.2),
        )
        self.play(
            FadeOut(VGroup(result_axes, result_labels, detail_curve, noise_line, assumption)),
            Transform(title, heading("One-way light versus two-way radar")),
            Transform(domain, Text("Received-power laws for fixed, unresolved point targets", font_size=23, color=BLUE).move_to(UP * 2.45)),
            FadeIn(paths), Create(law_axes), FadeIn(law_labels),
            Transform(caption, note("Same target properties • free-space propagation", GREEN)),
        )
        self.play(Create(passive), Create(active), run_time=2)
        doubling = VGroup(
            Circle(radius=0.1, color=BLUE).move_to(law_axes.c2p(2, -20 * np.log10(2))),
            Circle(radius=0.1, color=GREEN).move_to(law_axes.c2p(2, -40 * np.log10(2))),
        )
        self.play(Create(doubling), Transform(caption, note(
            "2× farther: passive receives 1/4 power; radar receives 1/16", YELLOW,
        )))
        self.wait(4)

        display_axes = Axes(x_range=[0, 100, 20], y_range=[-90, 50, 20],
                            x_length=10.8, y_length=4.2, tips=False).shift(DOWN * 0.35)
        display_labels = VGroup(
            Text("Range (m)", font_size=23).next_to(display_axes, DOWN, buff=0.1),
            Text("Displayed power (dB)", font_size=19).rotate(np.pi / 2).next_to(display_axes, LEFT, buff=0.7),
            *[Text(str(db), font_size=16).next_to(display_axes.c2p(0, db), LEFT, buff=0.1)
              for db in [-80, -40, 0, 40]],
        )
        received_power = abs(averaged_profile) ** 2
        relative_range = np.maximum(ranges, 1) / 10

        def weighted_profile(exponent):
            power = received_power * relative_range ** exponent
            levels = np.maximum(10 * np.log10(np.maximum(power, 1e-12)), -90)
            line = VMobject(color=GREEN, stroke_width=2)
            return line.set_points_as_corners([display_axes.c2p(r, db) for r, db in zip(ranges, levels)])

        assert np.isclose((1 / 2) ** 2, 0.25) and np.isclose((1 / 2) ** 4, 0.0625)
        self.play(
            FadeOut(VGroup(law_axes, law_labels, paths, passive, active, doubling)),
            Transform(title, heading("Choose the distance weighting of the recovered profile")),
            Transform(domain, Text("Raw radar power P(r) • nominal 1/r⁴ falloff", font_size=24, color=GREEN).move_to(UP * 2.45)),
            Create(display_axes), FadeIn(display_labels),
            Transform(detail_curve, weighted_profile(0)),
            Transform(caption, note("The recovered target ranges let us choose a display weighting", GREEN)),
            run_time=2,
        )
        self.wait(2)
        self.play(
            Transform(detail_curve, weighted_profile(2)),
            Transform(domain, Text("Eye-like weighting: P(r) × (r / r₀)²", font_size=25, color=BLUE).move_to(UP * 2.45)),
            Transform(caption, note("Nominal distance falloff changes from 1/r⁴ to 1/r²", BLUE)),
            run_time=3,
        )
        self.wait(3)
        self.play(
            Transform(detail_curve, weighted_profile(4)),
            Transform(domain, Text("Range compensation: P(r) × (r / r₀)⁴", font_size=25, color=YELLOW).move_to(UP * 2.45)),
            Transform(caption, note("Remove nominal distance loss to compare target strengths", YELLOW)),
            run_time=3,
        )
        weighting_note = Text("r₀ = 10 m • display normalization changes neither the measured data nor SNR", font_size=18)
        weighting_note.next_to(caption, UP, buff=0.03)
        self.play(FadeIn(weighting_note))
        self.wait(6)

